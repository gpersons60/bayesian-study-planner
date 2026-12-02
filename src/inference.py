from pgmpy.inference import VariableElimination

from src.cpts import build_model
from src.network_structure import VARIABLE_STATES


def success_probabilities(evidence: dict[str, str]) -> dict[str, float]:
    inference = VariableElimination(build_model())
    pass_state = VARIABLE_STATES["exam_success"][1]
    return {
        action: float(inference.query(
            variables=["exam_success"],
            evidence={**evidence, "study_action": action},
            show_progress=False,
        ).get_value(exam_success=pass_state))
        for action in VARIABLE_STATES["study_action"]
    }
