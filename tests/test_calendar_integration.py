import sys
import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

from src.calendar_integration import build_study_event, create_study_event


class TestCalendarIntegration(unittest.TestCase):
    start = datetime.fromisoformat("2026-12-03T09:00:00-08:00")

    def test_event_durations_and_timezone_data(self):
        for action, hours in {"light": 1, "moderate": 3, "intense": 5}.items():
            with self.subTest(action=action):
                event = build_study_event(action, self.start, "America/Los_Angeles")
                start = datetime.fromisoformat(event["start"]["dateTime"])
                end = datetime.fromisoformat(event["end"]["dateTime"])
                self.assertEqual((end - start).total_seconds(), hours * 3600)
                self.assertEqual(event["start"]["timeZone"], "America/Los_Angeles")
                self.assertIn(action.title(), event["summary"])

    def test_creation_inserts_event_and_rest_does_not_access_calendar(self):
        service = MagicMock()
        with patch("src.calendar_integration.calendar_service", return_value=service):
            event = build_study_event("moderate", self.start, "America/Los_Angeles")
            create_study_event(event, "test-id")
            service.events().insert.assert_called_once_with(calendarId="test-id", body=event)
            service.reset_mock()
            rest = build_study_event("rest", self.start, "America/Los_Angeles")
            self.assertIsNone(create_study_event(rest, "test-id"))
            service.events.assert_not_called()

    def test_preview_does_not_access_calendar(self):
        from src.demo import main

        args = ["src.demo", "--scenario", "struggling", "--preview-calendar", "--start",
                self.start.isoformat(), "--timezone", "America/Los_Angeles"]
        with patch.object(sys, "argv", args), \
                patch("src.calendar_integration.calendar_service") as service:
            main()
        service.assert_not_called()
