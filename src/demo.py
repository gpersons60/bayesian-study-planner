import argparse
from datetime import date, timedelta

from src.inference import success_probabilities
from src.main import days_until_exam
from src.network_structure import VARIABLE_STATES
from src.utility import evaluate_actions


SCENARIOS = {
    "advanced": ("Advanced", 14, "low", "easy", None),
    "struggling": ("Struggling", 3, "low", "hard", None),
    "stressed": ("Stressed", 3, "high", "hard", None),
    "low-mastery": ("Low mastery", 3, "low", None, "low"),
}
DURATIONS = {"rest": 0, "light": 1, "moderate": 3, "intense": 5}


def show_scenario(key: str, today: date) -> None:
    name, offset, stress, difficulty, mastery = SCENARIOS[key]
    exam_date = today + timedelta(days=offset)
    remaining = days_until_exam(exam_date, today)
    urgency = "near" if remaining <= 7 else "far"
    evidence = {"stress_level": stress, "exam_urgency": urgency}
    if difficulty:
        evidence.update({f"concept_{i}_difficulty": difficulty for i in range(1, 4)})
    if mastery:
        evidence.update({f"concept_{i}_mastery": mastery for i in range(1, 4)})

    difficulties = ", ".join(f"Concept {i}: {difficulty}" for i in range(1, 4)) if difficulty else "not provided"
    observed = ", ".join(f"Concept {i}: {mastery}" for i in range(1, 4)) if mastery else "none"
    probabilities = success_probabilities(evidence)
    utilities = evaluate_actions(evidence)
    recommended = max(VARIABLE_STATES["study_action"], key=utilities.__getitem__)

    print(f"\nScenario: {name}")
    print(f"Exam date: {exam_date.isoformat()} ({remaining} days remaining)")
    print(f"Concept difficulties: {difficulties}")
    print(f"Observed mastery: {observed}")
    print(f"Stress level: {stress}; exam urgency: {urgency}")
    for action in VARIABLE_STATES["study_action"]:
        duration = DURATIONS[action]
        unit = "hour" if duration == 1 else "hours"
        print(f"  {action}: P(pass)={probabilities[action]:.1%}; "
              f"expected utility={utilities[action]:.2f}; duration={duration} {unit}")
    duration = DURATIONS[recommended]
    unit = "hour" if duration == 1 else "hours"
    print(f"Recommended action: {recommended} ({duration} {unit})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate Bayesian Study Planner scenarios.")
    parser.add_argument("--scenario", choices=SCENARIOS, help="Run one scenario instead of all four.")
    args = parser.parse_args()
    print("SIMULATION ONLY - no calendar events have been created.")
    today = date.today()
    for key in [args.scenario] if args.scenario else SCENARIOS:
        show_scenario(key, today)


if __name__ == "__main__":
    main()
