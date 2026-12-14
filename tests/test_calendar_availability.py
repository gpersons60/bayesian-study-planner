import unittest
from datetime import date, datetime, timezone
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from src.calendar_availability import find_earliest_study_slot, get_busy_intervals


LOCAL = ZoneInfo("America/Los_Angeles")
MIN = datetime(2026, 1, 1, tzinfo=timezone.utc)
MAX = datetime(2026, 1, 8, tzinfo=timezone.utc)


class TestCalendarAvailability(unittest.TestCase):
    def fetch(self, pages):
        service = MagicMock()
        service.events().list.return_value.execute.side_effect = pages
        with patch("src.calendar_availability.calendar_service", return_value=service):
            intervals = get_busy_intervals("student-calendar", MIN, MAX, LOCAL.key)
        return intervals, service

    def test_empty_calendar_uses_bounded_expanded_event_query(self):
        intervals, service = self.fetch([{"items": []}])
        self.assertEqual(intervals, [])
        args = service.events().list.call_args.kwargs
        self.assertEqual(args["calendarId"], "student-calendar")
        self.assertEqual(args["timeMin"], "2025-12-31T16:00:00-08:00")
        self.assertEqual(args["timeMax"], "2026-01-07T16:00:00-08:00")
        self.assertTrue(args["singleEvents"])
        self.assertEqual(args["timeZone"], LOCAL.key)

    def test_pagination_includes_recurring_instances(self):
        def occurrence(hour):
            return {
                "recurringEventId": "weekly-class",
                "start": {"dateTime": f"2026-01-02T{hour:02}:00:00-08:00"},
                "end": {"dateTime": f"2026-01-02T{hour + 1:02}:00:00-08:00"},
            }

        intervals, service = self.fetch([
            {"items": [occurrence(9)], "nextPageToken": "next"},
            {"items": [occurrence(11)]},
        ])
        self.assertEqual(len(intervals), 2)
        self.assertEqual(service.events().list.call_count, 2)
        self.assertEqual(service.events().list.call_args_list[1].kwargs["pageToken"], "next")

    def test_all_day_end_is_exclusive_and_cancelled_or_free_events_are_ignored(self):
        events = [
            {"start": {"date": "2026-01-02"}, "end": {"date": "2026-01-03"}},
            {"status": "cancelled", "start": {"date": "2026-01-02"},
             "end": {"date": "2026-01-03"}},
            {"transparency": "transparent", "start": {"date": "2026-01-02"},
             "end": {"date": "2026-01-03"}},
        ]
        intervals, _ = self.fetch([{"items": events}])
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0][0], datetime(2026, 1, 2, tzinfo=LOCAL))
        self.assertEqual(intervals[0][1], datetime(2026, 1, 3, tzinfo=LOCAL))

    def test_slot_uses_local_timezone_and_event_buffer(self):
        now = datetime(2026, 6, 1, 15, tzinfo=timezone.utc)
        event = (datetime(2026, 6, 1, 9, 30, tzinfo=LOCAL),
                 datetime(2026, 6, 1, 10, 30, tzinfo=LOCAL))
        slot = find_earliest_study_slot([event], 2, date(2026, 6, 2), LOCAL.key, now)
        self.assertEqual(slot, (
            datetime(2026, 6, 1, 10, 45, tzinfo=LOCAL),
            datetime(2026, 6, 1, 12, 45, tzinfo=LOCAL),
        ))

    def test_empty_calendar_rest_and_no_availability(self):
        now = datetime(2026, 6, 1, 15, tzinfo=timezone.utc)
        self.assertEqual(
            find_earliest_study_slot([], 2, date(2026, 6, 2), LOCAL.key, now),
            (datetime(2026, 6, 1, 9, tzinfo=LOCAL),
             datetime(2026, 6, 1, 11, tzinfo=LOCAL)),
        )
        self.assertIsNone(find_earliest_study_slot([], 0, date(2026, 6, 2), LOCAL.key, now))
        occupied = (datetime(2026, 6, 1, 9, tzinfo=LOCAL),
                    datetime(2026, 6, 1, 21, tzinfo=LOCAL))
        self.assertIsNone(find_earliest_study_slot(
            [occupied], 2, date(2026, 6, 2), LOCAL.key, now
        ))


if __name__ == "__main__":
    unittest.main()
