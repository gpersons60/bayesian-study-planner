import subprocess
import sys
import unittest

from src.network_structure import VARIABLE_STATES


class TestDemo(unittest.TestCase):
    def run_demo(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "src.demo", *args],
            capture_output=True, text=True, check=True,
        ).stdout

    def test_all_scenarios_display_details_and_recommendations(self):
        output = self.run_demo()
        self.assertIn("SIMULATION ONLY", output)
        self.assertIn("no calendar events have been created", output)
        self.assertEqual(output.count("Scenario:"), 4)
        self.assertIn("(14 days remaining)", output)
        self.assertEqual(output.count("(3 days remaining)"), 3)
        for label in (
            "Exam date:", "days remaining", "Concept difficulties:",
            "Observed mastery:", "Stress level:", "exam urgency:",
            "P(pass)=", "expected utility=", "duration=",
        ):
            self.assertIn(label, output)
        self.assertEqual(output.count("expected utility="), 16)
        for scenario, action in {
            "Advanced": "rest", "Struggling": "moderate",
            "Stressed": "light", "Low mastery": "intense",
        }.items():
            self.assertIn(f"Scenario: {scenario}", output)
            self.assertIn(f"Recommended action: {action}", output)
        for action in VARIABLE_STATES["study_action"]:
            self.assertIn(f"  {action}: P(pass)=", output)

    def test_individual_scenario_selection(self):
        output = self.run_demo("--scenario", "stressed")
        self.assertEqual(output.count("Scenario:"), 1)
        self.assertIn("Scenario: Stressed", output)
        self.assertIn("Recommended action: light (1 hour)", output)


if __name__ == "__main__":
    unittest.main()
