from src.inference import success_probabilities
from src.network_structure import VARIABLE_STATES


STRESS_COSTS = {"rest": 0, "light": 2, "moderate": 8, "intense": 18}
STRESS_MULTIPLIERS = {"low": 1.0, "high": 1.5}


def evaluate_actions(evidence: dict[str, str]) -> dict[str, float]:
    if "stress_level" not in evidence:
        raise ValueError("evidence must include stress_level")
    stress_multiplier = STRESS_MULTIPLIERS[evidence["stress_level"]]
    probabilities = success_probabilities(evidence)
    return {
        action: 100 * probabilities[action] - STRESS_COSTS[action] * stress_multiplier
        for action in VARIABLE_STATES["study_action"]
    }


def recommend_action(evidence: dict[str, str]) -> str:
    utilities = evaluate_actions(evidence)
    return max(VARIABLE_STATES["study_action"], key=utilities.__getitem__)
