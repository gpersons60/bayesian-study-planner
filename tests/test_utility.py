import unittest
from unittest.mock import patch

from src.network_structure import VARIABLE_STATES
from src.utility import evaluate_actions, recommend_action


class TestExpectedUtility(unittest.TestCase):
    def test_all_actions_receive_an_expected_utility(self):
        utilities = evaluate_actions({"stress_level": "low"})
        self.assertEqual(set(utilities), set(VARIABLE_STATES["study_action"]))

    def test_utility_uses_success_probability_and_stress_cost(self):
        probabilities = {"rest": 0.5, "light": 0.6, "moderate": 0.7, "intense": 0.8}
        with patch("src.utility.success_probabilities", return_value=probabilities):
            utilities = evaluate_actions({"stress_level": "high"})
        self.assertEqual(utilities, {"rest": 50, "light": 57, "moderate": 58, "intense": 53})

    def test_recommendation_has_highest_expected_utility(self):
        evidence = {
            "concept_1_difficulty": "hard", "concept_2_difficulty": "hard",
            "concept_3_difficulty": "hard", "stress_level": "low",
            "exam_urgency": "near",
        }
        utilities = evaluate_actions(evidence)
        self.assertEqual(recommend_action(evidence), max(utilities, key=utilities.__getitem__))

    def test_missing_stress_level_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_actions({})

    def test_advanced_student_is_recommended_rest(self):
        evidence = {
            "concept_1_difficulty": "easy", "concept_2_difficulty": "easy",
            "concept_3_difficulty": "easy", "stress_level": "low",
            "exam_urgency": "far",
        }
        self.assertEqual(recommend_action(evidence), "rest")

    def test_struggling_low_stress_student_is_recommended_moderate(self):
        evidence = {
            "concept_1_difficulty": "hard", "concept_2_difficulty": "hard",
            "concept_3_difficulty": "hard", "stress_level": "low",
            "exam_urgency": "near",
        }
        self.assertEqual(recommend_action(evidence), "moderate")

    def test_struggling_high_stress_student_is_recommended_light(self):
        evidence = {
            "concept_1_difficulty": "hard", "concept_2_difficulty": "hard",
            "concept_3_difficulty": "hard", "stress_level": "high",
            "exam_urgency": "near",
        }
        self.assertEqual(recommend_action(evidence), "light")

    def test_low_mastery_student_is_recommended_intense(self):
        evidence = {
            "concept_1_mastery": "low", "concept_2_mastery": "low",
            "concept_3_mastery": "low", "stress_level": "low",
            "exam_urgency": "near",
        }
        self.assertEqual(recommend_action(evidence), "intense")


if __name__ == "__main__":
    unittest.main()
