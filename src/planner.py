from datetime import date, datetime

from src.calendar_integration import DURATIONS
from src.inference import success_probabilities
from src.main import days_until_exam
from src.utility import evaluate_actions


def plan_study(
    course_name: str,
    topics: list[str],
    difficulties: list[str],
    masteries: list[str],
    stress_level: str,
    exam_date: date | str,
) -> dict:
    if not isinstance(course_name, str) or not course_name.strip():
        raise ValueError("course_name must be a non-empty string.")
    if any(not isinstance(values, (list, tuple)) or len(values) != 3
           for values in (topics, difficulties, masteries)):
        raise ValueError("Provide exactly three topics, difficulties, and mastery values.")
    if any(not isinstance(topic, str) or not topic.strip() for topic in topics):
        raise ValueError("Topic names must be non-empty strings.")
    if len(set(topics)) != 3:
        raise ValueError("Topic names must be unique.")
    if any(not isinstance(value, str) or value not in {"easy", "hard"}
           for value in difficulties):
        raise ValueError("Each difficulty must be 'easy' or 'hard'.")
    if any(not isinstance(value, str) or value not in {"low", "high", "unknown"}
           for value in masteries):
        raise ValueError("Each mastery must be 'low', 'high', or 'unknown'.")
    if not isinstance(stress_level, str) or stress_level not in {"low", "high"}:
        raise ValueError("stress_level must be 'low' or 'high'.")
    if isinstance(exam_date, str):
        try:
            exam_date = date.fromisoformat(exam_date)
        except ValueError as error:
            raise ValueError("exam_date must be a valid ISO date (YYYY-MM-DD).") from error
    elif not isinstance(exam_date, date) or isinstance(exam_date, datetime):
        raise ValueError("exam_date must be a date or ISO date string.")

    days_remaining = days_until_exam(exam_date)
    if days_remaining < 0:
        raise ValueError("The exam date cannot be in the past.")
    urgency = "near" if days_remaining <= 7 else "far"
    evidence = {"stress_level": stress_level, "exam_urgency": urgency}
    for index, (difficulty, mastery) in enumerate(zip(difficulties, masteries), 1):
        evidence[f"concept_{index}_difficulty"] = difficulty
        if mastery != "unknown":
            evidence[f"concept_{index}_mastery"] = mastery

    probabilities = success_probabilities(evidence)
    utilities = evaluate_actions(evidence)
    action = max(utilities, key=utilities.__getitem__)
    return {
        "course": course_name,
        "topics": [
            {"name": topic, "difficulty": difficulty, "mastery": mastery}
            for topic, difficulty, mastery in zip(topics, difficulties, masteries)
        ],
        "stress_level": stress_level,
        "exam_date": exam_date.isoformat(),
        "days_remaining": days_remaining,
        "urgency": urgency,
        "pass_probabilities": probabilities,
        "expected_utilities": utilities,
        "recommended_action": action,
        "duration_hours": DURATIONS[action],
    }
