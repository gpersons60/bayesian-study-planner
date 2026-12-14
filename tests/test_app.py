import importlib.util
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch


if importlib.util.find_spec("streamlit"):
    from streamlit.testing.v1 import AppTest
else:
    AppTest = None


@unittest.skipIf(AppTest is None, "Install requirements.txt to run Streamlit AppTest cases")
class TestStudyPlannerApp(unittest.TestCase):
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    result = {
        "course": "Biology 101",
        "topics": [],
        "stress_level": "low",
        "exam_date": "2030-01-01",
        "days_remaining": 14,
        "urgency": "far",
        "pass_probabilities": {"rest": .5, "light": .6, "moderate": .7, "intense": .8},
        "expected_utilities": {"rest": 50, "light": 58, "moderate": 62, "intense": 58},
        "recommended_action": "moderate",
        "duration_hours": 3,
    }

    def test_submit_renders_plan_and_saves_latest_result(self):
        with patch("src.planner.plan_study", return_value=self.result) as planner:
            app = AppTest.from_file(str(self.app_path)).run()
            app.button(key="submit_plan").click().run()

        planner.assert_called_once()
        self.assertEqual(app.session_state["latest_plan"], self.result)
        self.assertTrue(any("Moderate study" in item.value for item in app.success))
        self.assertEqual(len(app.dataframe), 1)
        self.assertFalse(app.exception)

    def test_invalid_input_shows_clear_error(self):
        app = AppTest.from_file(str(self.app_path)).run()
        app.text_input(key="course_name").set_value("")
        app.button(key="submit_plan").click().run()
        self.assertTrue(any("course_name must be a non-empty string" in item.value for item in app.error))
        self.assertNotIn("latest_plan", app.session_state)


if __name__ == "__main__":
    unittest.main()
