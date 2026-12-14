import importlib.util
import unittest
from datetime import date, datetime, time, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo


if importlib.util.find_spec("streamlit"):
    from streamlit.testing.v1 import AppTest
else:
    AppTest = None


@unittest.skipIf(AppTest is None, "Install requirements.txt to run Streamlit AppTest cases")
class TestStudyPlannerApp(unittest.TestCase):
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    timezone = "America/Vancouver"
    zone = ZoneInfo(timezone)

    def make_plan(self, action="moderate"):
        exam_date = datetime.now(self.zone).date() + timedelta(days=7)
        return {
            "course": "Biology 101", "topics": [], "stress_level": "low",
            "exam_date": exam_date.isoformat(), "days_remaining": 7, "urgency": "near",
            "pass_probabilities": {"rest": .5, "light": .6, "moderate": .7, "intense": .8},
            "expected_utilities": {"rest": 50, "light": 58, "moderate": 62, "intense": 58},
            "recommended_action": action,
            "duration_hours": 0 if action == "rest" else 3,
        }

    def make_slot(self):
        start = datetime.combine(
            datetime.now(self.zone).date() + timedelta(days=1), time(10), self.zone
        )
        return start, start + timedelta(hours=3)

    def submit_plan(self, app):
        app.button(key="submit_plan").click().run()

    def test_submit_renders_plan_and_saves_latest_result(self):
        result = self.make_plan()
        with patch("src.planner.plan_study", return_value=result) as planner:
            app = AppTest.from_file(str(self.app_path)).run()
            self.submit_plan(app)

        planner.assert_called_once()
        self.assertEqual(app.session_state["latest_plan"], result)
        self.assertTrue(any("Moderate study" in item.value for item in app.success))
        self.assertEqual(len(app.dataframe), 1)
        self.assertFalse(app.exception)

    def test_invalid_input_shows_clear_error(self):
        app = AppTest.from_file(str(self.app_path)).run()
        app.text_input(key="course_name").set_value("")
        app.button(key="submit_plan").click().run()
        self.assertTrue(any("course_name must be a non-empty string" in item.value for item in app.error))
        self.assertNotIn("latest_plan", app.session_state)

    def test_rest_does_not_query_calendar(self):
        result = self.make_plan("rest")
        with patch("src.planner.plan_study", return_value=result), \
                patch("src.calendar_availability.get_busy_intervals") as busy:
            app = AppTest.from_file(str(self.app_path)).run()
            self.submit_plan(app)
        self.assertTrue(any("no study session is required" in item.value.lower() for item in app.info))
        busy.assert_not_called()

    def test_availability_search_only_previews_and_clears_on_new_plan(self):
        result, slot = self.make_plan(), self.make_slot()
        event = {"summary": "Study session: Moderate study"}
        with patch("src.planner.plan_study", return_value=result), \
                patch("src.calendar_availability.get_busy_intervals", return_value=[]) as busy, \
                patch("src.calendar_availability.find_earliest_study_slot", return_value=slot) as finder, \
                patch("src.calendar_integration.build_study_event", return_value=event), \
                patch("src.calendar_integration.create_study_event") as create:
            app = AppTest.from_file(str(self.app_path)).run()
            self.submit_plan(app)
            app.text_input(key="destination_calendar_id").set_value("course-study")
            app.button(key="find_available_time").click().run()
            self.assertEqual(app.session_state["calendar_proposal"]["event"], event)
            self.assertEqual(busy.call_count, 2)
            self.assertEqual(
                [call.args[0] for call in busy.call_args_list],
                ["primary", "course-study"],
            )
            finder.assert_called_once()
            create.assert_not_called()
            self.submit_plan(app)
            self.assertNotIn("calendar_proposal", app.session_state)

    def test_explicit_creation_rechecks_and_deduplicates_calendar_queries(self):
        result, slot = self.make_plan(), self.make_slot()
        event = {"summary": "Study session: Moderate study"}
        with patch("src.planner.plan_study", return_value=result), \
                patch("src.calendar_availability.get_busy_intervals", return_value=[]) as busy, \
                patch("src.calendar_availability.find_earliest_study_slot", return_value=slot), \
                patch("src.calendar_integration.build_study_event", return_value=event), \
                patch("src.calendar_integration.create_study_event") as create:
            app = AppTest.from_file(str(self.app_path)).run()
            self.submit_plan(app)
            app.text_input(key="commitments_calendar_id").set_value("course-study")
            app.text_input(key="destination_calendar_id").set_value("course-study")
            app.button(key="find_available_time").click().run()
            create.assert_not_called()
            app.button(key="create_calendar_event").click().run()

        self.assertEqual(busy.call_count, 2)
        create.assert_called_once_with(event, "course-study")
        self.assertTrue(app.session_state["calendar_proposal"]["created"])

    def test_primary_destination_is_rejected_without_calendar_query(self):
        with patch("src.planner.plan_study", return_value=self.make_plan()), \
                patch("src.calendar_availability.get_busy_intervals") as busy:
            app = AppTest.from_file(str(self.app_path)).run()
            self.submit_plan(app)
            app.text_input(key="destination_calendar_id").set_value("primary")
            app.button(key="find_available_time").click().run()
        self.assertTrue(any("other than 'primary'" in item.value for item in app.error))
        busy.assert_not_called()

    def test_new_conflict_clears_proposal_and_requires_search_again(self):
        result, slot = self.make_plan(), self.make_slot()
        conflict = (slot[0] - timedelta(minutes=5), slot[0] + timedelta(minutes=30))
        with patch("src.planner.plan_study", return_value=result), \
                patch("src.calendar_availability.get_busy_intervals",
                      side_effect=[[], [conflict]]) as busy, \
                patch("src.calendar_availability.find_earliest_study_slot", return_value=slot), \
                patch("src.calendar_integration.build_study_event",
                      return_value={"summary": "Study session"}), \
                patch("src.calendar_integration.create_study_event") as create:
            app = AppTest.from_file(str(self.app_path)).run()
            self.submit_plan(app)
            app.text_input(key="commitments_calendar_id").set_value("course-study")
            app.text_input(key="destination_calendar_id").set_value("course-study")
            app.button(key="find_available_time").click().run()
            app.button(key="create_calendar_event").click().run()
        self.assertEqual(busy.call_count, 2)
        self.assertTrue(any("no longer available" in item.value for item in app.warning))
        self.assertNotIn("calendar_proposal", app.session_state)
        create.assert_not_called()

    def test_calendar_errors_are_shown_without_affecting_recommendation(self):
        with patch("src.planner.plan_study", return_value=self.make_plan()), \
                patch("src.calendar_availability.get_busy_intervals",
                      side_effect=FileNotFoundError("credentials.json missing")), \
                patch("src.calendar_integration.create_study_event") as create:
            app = AppTest.from_file(str(self.app_path)).run()
            self.submit_plan(app)
            app.text_input(key="destination_calendar_id").set_value("course-study")
            app.button(key="find_available_time").click().run()
        self.assertTrue(any("Could not check Calendar availability" in item.value for item in app.error))
        self.assertIn("latest_plan", app.session_state)
        create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
