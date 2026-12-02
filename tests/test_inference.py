import unittest

from src.inference import success_probabilities
from src.network_structure import VARIABLE_STATES


class TestSuccessProbabilities(unittest.TestCase):
    def test_returns_valid_probabilities_for_each_action(self):
        probabilities = success_probabilities({
            "concept_1_difficulty": "easy", "concept_2_difficulty": "easy",
            "concept_3_difficulty": "easy", "stress_level": "low",
            "exam_urgency": "near",
        })
        self.assertEqual(set(probabilities), set(VARIABLE_STATES["study_action"]))
        for probability in probabilities.values():
            self.assertGreaterEqual(probability, 0)
            self.assertLessEqual(probability, 1)

    def test_easy_concepts_outperform_hard_concepts_with_unobserved_mastery(self):
        common = {"stress_level": "low", "exam_urgency": "near"}
        easy = success_probabilities({**common, **{
            f"concept_{number}_difficulty": "easy" for number in range(1, 4)
        }})
        hard = success_probabilities({**common, **{
            f"concept_{number}_difficulty": "hard" for number in range(1, 4)
        }})
        for action in VARIABLE_STATES["study_action"]:
            self.assertGreater(easy[action], hard[action])

    def test_more_intensive_study_increases_success(self):
        probabilities = success_probabilities({
            **{f"concept_{number}_difficulty": "hard" for number in range(1, 4)},
            "stress_level": "high", "exam_urgency": "near",
        })
        self.assertLess(
            probabilities["rest"], probabilities["light"],
        )
        self.assertLess(probabilities["light"], probabilities["moderate"])
        self.assertLess(probabilities["moderate"], probabilities["intense"])

    def test_low_stress_increases_success(self):
        evidence = {
            "concept_1_difficulty": "hard", "concept_2_difficulty": "easy",
            "concept_3_difficulty": "hard", "exam_urgency": "near",
        }
        low_stress = success_probabilities({**evidence, "stress_level": "low"})
        high_stress = success_probabilities({**evidence, "stress_level": "high"})
        for action in VARIABLE_STATES["study_action"]:
            self.assertGreater(low_stress[action], high_stress[action])

    def test_matches_hand_calculated_probability(self):
        evidence = {
            **{f"concept_{number}_mastery": "high" for number in range(1, 4)},
            "stress_level": "low", "exam_urgency": "far",
        }
        self.assertAlmostEqual(success_probabilities(evidence)["rest"], 0.81)

    def test_accepts_partially_observed_mastery(self):
        evidence = {
            **{f"concept_{number}_difficulty": "hard" for number in range(1, 4)},
            "stress_level": "high", "exam_urgency": "near",
        }
        unobserved = success_probabilities(evidence)
        observed = success_probabilities({**evidence, "concept_1_mastery": "high"})
        self.assertGreater(observed["rest"], unobserved["rest"])


if __name__ == "__main__":
    unittest.main()
