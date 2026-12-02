from itertools import product

import numpy as np
from pgmpy.factors.discrete import TabularCPD

from src.network_structure import VARIABLE_STATES, build_network


# Handcrafted coursework assumptions, not probabilities learned from students.
DIFFICULTY_PRIORS = {f"concept_{i}_difficulty": {"easy": 0.5, "hard": 0.5} for i in range(1, 4)}
ROOT_PRIORS = {
    **DIFFICULTY_PRIORS,
    "stress_level": {"low": 0.6, "high": 0.4},
    "exam_urgency": {"far": 0.6, "near": 0.4},
    "study_action": {"rest": 0.25, "light": 0.25, "moderate": 0.25, "intense": 0.25},
}
HIGH_MASTERY_PROBABILITIES = {
    "concept_1": {"easy": 0.80, "hard": 0.35},
    "concept_2": {"easy": 0.75, "hard": 0.30},
    "concept_3": {"easy": 0.70, "hard": 0.25},
}
STUDY_ACTION_BASE = {"rest": 0, "light": 0.06, "moderate": 0.13, "intense": 0.20}


def build_model():
    model = build_network()
    cpds = []
    for variable, probabilities in ROOT_PRIORS.items():
        cpds.append(TabularCPD(
            variable, len(VARIABLE_STATES[variable]),
            np.array([[probabilities[state]] for state in VARIABLE_STATES[variable]]),
            state_names={variable: VARIABLE_STATES[variable]},
        ))

    for concept, probabilities in HIGH_MASTERY_PROBABILITIES.items():
        difficulty, mastery = f"{concept}_difficulty", f"{concept}_mastery"
        high = [probabilities[state] for state in VARIABLE_STATES[difficulty]]
        cpds.append(TabularCPD(
            mastery, 2, np.array([[1 - probability for probability in high], high]),
            evidence=[difficulty], evidence_card=[2],
            state_names={mastery: VARIABLE_STATES[mastery], difficulty: VARIABLE_STATES[difficulty]},
        ))

    parents = [f"concept_{i}_mastery" for i in range(1, 4)]
    parents += ["stress_level", "exam_urgency", "study_action"]
    values = [[], []]
    for states in product(*(VARIABLE_STATES[parent] for parent in parents)):
        mastery_count = states[:3].count("high")
        stress, urgency, action = states[3:]
        stress_bonus = 0.10 if stress == "low" else 0
        urgency_bonus = 0.05 if urgency == "far" else 0
        urgency_multiplier = 1.0 if urgency == "far" else 1.5
        study_bonus = STUDY_ACTION_BASE[action] * (3 - mastery_count) / 3 * urgency_multiplier
        pass_probability = 0.12 + 0.18 * mastery_count + stress_bonus + urgency_bonus + study_bonus
        values[0].append(1 - pass_probability)
        values[1].append(pass_probability)
    cpds.append(TabularCPD(
        "exam_success", 2, np.array(values), evidence=parents,
        evidence_card=[len(VARIABLE_STATES[parent]) for parent in parents],
        state_names={variable: VARIABLE_STATES[variable] for variable in ["exam_success", *parents]},
    ))
    model.add_cpds(*cpds)
    return model
