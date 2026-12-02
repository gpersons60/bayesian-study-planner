import unittest

from src.cpts import build_model
from src.network_structure import VARIABLE_STATES


class TestConditionalProbabilityTables(unittest.TestCase):
    def test_model_has_all_valid_cpds(self):
        model = build_model()
        self.assertTrue(model.check_model())
        self.assertEqual({cpd.variable for cpd in model.get_cpds()}, set(VARIABLE_STATES))
        for cpd in model.get_cpds():
            for total in cpd.get_values().sum(axis=0):
                self.assertAlmostEqual(total, 1.0)

    def test_harder_concepts_have_lower_high_mastery_probability(self):
        model = build_model()
        for number in range(1, 4):
            mastery = f"concept_{number}_mastery"
            difficulty = f"concept_{number}_difficulty"
            cpd = model.get_cpds(mastery)
            self.assertGreater(
                cpd.get_value(**{mastery: "high", difficulty: "easy"}),
                cpd.get_value(**{mastery: "high", difficulty: "hard"}),
            )

    def pass_probability(self, mastery, action):
        return build_model().get_cpds("exam_success").get_value(
            exam_success="pass",
            concept_1_mastery=mastery, concept_2_mastery=mastery,
            concept_3_mastery=mastery, stress_level="low",
            exam_urgency="near", study_action=action,
        )

    def test_mastery_and_intensive_study_raise_success_probability(self):
        self.assertGreater(self.pass_probability("high", "rest"), self.pass_probability("low", "rest"))
        low_gain = self.pass_probability("low", "intense") - self.pass_probability("low", "rest")
        high_gain = self.pass_probability("high", "intense") - self.pass_probability("high", "rest")
        self.assertGreater(low_gain, 0)
        self.assertGreater(low_gain, high_gain)


if __name__ == "__main__":
    unittest.main()
