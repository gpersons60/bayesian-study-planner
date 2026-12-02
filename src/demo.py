import argparse
from datetime import date, datetime, timedelta

from src.calendar_integration import DURATIONS, build_study_event, create_study_event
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
def show_scenario(key: str, today: date) -> str:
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
    return recommended


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate Bayesian Study Planner scenarios.")
    parser.add_argument("--scenario", choices=SCENARIOS, help="Run one scenario instead of all four.")
    calendar = parser.add_mutually_exclusive_group()
    calendar.add_argument("--preview-calendar", action="store_true", help="Preview a study event without saving it.")
    calendar.add_argument("--create-calendar-event", action="store_true", help="Create an event on a test calendar.")
    parser.add_argument("--start", type=datetime.fromisoformat,
                        help="Timezone-aware ISO datetime, e.g. 2026-12-03T09:00:00-08:00.")
    parser.add_argument("--timezone", help="Calendar timezone, e.g. America/Los_Angeles.")
    parser.add_argument("--calendar-id", help="Explicit test calendar ID (never use primary).")
    parser.add_argument("--confirm-calendar-create", action="store_true", help="Confirm explicit event creation.")
    args = parser.parse_args()
    calendar_action = args.preview_calendar or args.create_calendar_event
    if calendar_action and (not args.scenario or not args.start or not args.timezone):
        parser.error("calendar actions require --scenario, --start, and --timezone")
    if calendar_action:
        start = args.start
        if start.tzinfo is None or start.utcoffset() is None:
            parser.error("--start must include a timezone offset")
        if args.create_calendar_event and (
            not args.calendar_id or args.calendar_id.strip().lower() == "primary"
            or not args.confirm_calendar_create
        ):
            parser.error("creation requires a non-primary --calendar-id and --confirm-calendar-create")
        print("Calendar action requested; no event is created unless explicitly confirmed.")
    else:
        print("SIMULATION ONLY - no calendar events have been created.")
    today = date.today()
    for key in [args.scenario] if args.scenario else SCENARIOS:
        recommendation = show_scenario(key, today)
        if calendar_action:
            event = build_study_event(recommendation, start, args.timezone)
            if event is None:
                print("No calendar event: recommendation is rest.")
            elif args.preview_calendar:
                print(f"Calendar preview (not saved): {event['summary']}")
                print(f"  Start: {event['start']['dateTime']} ({event['start']['timeZone']})")
                print(f"  End: {event['end']['dateTime']} ({event['end']['timeZone']})")
            else:
                create_study_event(event, args.calendar_id)
                print(f"Created calendar event: {event['summary']}")


if __name__ == "__main__":
    main()
