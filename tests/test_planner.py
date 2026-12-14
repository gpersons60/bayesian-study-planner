import unittest
from datetime import date
from unittest.mock import patch

from src.planner import plan_study


class TestStudyPlanner(unittest.TestCase):
    def setUp(self):
        self.inputs = ("Biology", ["Cells", "Genes", "Ecology"],
                       ["easy", "hard", "easy"], ["high", "unknown", "low"],
                       "low", date(2030, 1, 1))

    @patch("src.planner.days_until_exam", return_value=7)
    @patch("src.planner.evaluate_actions",
           return_value={"rest": 1, "light": 2, "moderate": 5, "intense": 3})
    @patch("src.planner.success_probabilities",
           return_value={"rest": .1, "light": .2, "moderate": .3, "intense": .4})
    def test_maps_topics_omits_unknown_and_recommends_highest_utility(
        self, success, utilities, days
    ):
        result = plan_study(*self.inputs)
        evidence = {
            "stress_level": "low", "exam_urgency": "near",
            "concept_1_difficulty": "easy", "concept_1_mastery": "high",
            "concept_2_difficulty": "hard",
            "concept_3_difficulty": "easy", "concept_3_mastery": "low",
        }
        success.assert_called_once_with(evidence)
        utilities.assert_called_once_with(evidence)
        days.assert_called_once_with(self.inputs[-1])
        self.assertEqual(result["topics"][1], {
            "name": "Genes", "difficulty": "hard", "mastery": "unknown",
        })
        self.assertEqual(result["recommended_action"], "moderate")
        self.assertEqual(result["duration_hours"], 3)
        self.assertEqual(result["pass_probabilities"]["intense"], .4)

    def test_urgency_boundary(self):
        for remaining, urgency in ((7, "near"), (8, "far")):
            with self.subTest(days=remaining), \
                    patch("src.planner.days_until_exam", return_value=remaining), \
                    patch("src.planner.success_probabilities", return_value={"rest": 0}), \
                    patch("src.planner.evaluate_actions", return_value={"rest": 0}):
                result = plan_study(*self.inputs)
                self.assertEqual(result["days_remaining"], remaining)
                self.assertEqual(result["urgency"], urgency)

    def test_rejects_invalid_values_and_past_exam(self):
        for index, value, message in (
            (1, ["Only one"], "exactly three"),
            (2, ["easy", ["invalid"], "hard"], "difficulty"),
            (3, ["low", "maybe", "high"], "mastery"),
            (4, "medium", "stress_level"),
            (5, "not-a-date", "ISO date"),
        ):
            with self.subTest(message=message):
                values = list(self.inputs)
                values[index] = value
                with self.assertRaisesRegex(ValueError, message):
                    plan_study(*values)
        with patch("src.planner.days_until_exam", return_value=-1):
            with self.assertRaisesRegex(ValueError, "past"):
                plan_study(*self.inputs)


if __name__ == "__main__":
    unittest.main()
