from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from src.calendar_integration import calendar_service


def _event_datetime(value: dict, local_zone: ZoneInfo) -> datetime:
    if "date" in value:
        return datetime.combine(date.fromisoformat(value["date"]), time.min, local_zone)
    parsed = datetime.fromisoformat(value["dateTime"].replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(value.get("timeZone", local_zone.key)))
    return parsed.astimezone(local_zone)


def get_busy_intervals(
    calendar_id: str,
    time_min: datetime,
    time_max: datetime,
    timezone: str,
) -> list[tuple[datetime, datetime]]:
    if (time_min.tzinfo is None or time_min.utcoffset() is None
            or time_max.tzinfo is None or time_max.utcoffset() is None):
        raise ValueError("time_min and time_max must be timezone-aware.")
    if time_min >= time_max:
        raise ValueError("time_min must be earlier than time_max.")

    local_zone = ZoneInfo(timezone)
    params = {
        "calendarId": calendar_id,
        "timeMin": time_min.astimezone(local_zone).isoformat(),
        "timeMax": time_max.astimezone(local_zone).isoformat(),
        "singleEvents": True,
        "timeZone": timezone,
    }
    events = calendar_service().events()
    intervals = []
    while True:
        response = events.list(**params).execute()
        for event in response.get("items", []):
            if event.get("status") == "cancelled" or event.get("transparency") == "transparent":
                continue
            start = _event_datetime(event["start"], local_zone)
            end = _event_datetime(event["end"], local_zone)
            intervals.append((start, end))
        page_token = response.get("nextPageToken")
        if not page_token:
            break
        params["pageToken"] = page_token
    return sorted(intervals)


def find_earliest_study_slot(
    busy_intervals: list[tuple[datetime, datetime]],
    duration_hours: int,
    exam_date: date,
    timezone: str,
    now: datetime,
) -> tuple[datetime, datetime] | None:
    if duration_hours < 0:
        raise ValueError("duration_hours cannot be negative.")
    if duration_hours == 0:
        return None
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware.")
    if not isinstance(exam_date, date) or isinstance(exam_date, datetime):
        raise ValueError("exam_date must be a date.")

    local_zone = ZoneInfo(timezone)
    local_now = now.astimezone(local_zone)
    buffer = timedelta(minutes=15)
    duration = timedelta(hours=duration_hours)
    buffered = []
    for start, end in busy_intervals:
        if (start.tzinfo is None or start.utcoffset() is None
                or end.tzinfo is None or end.utcoffset() is None or end <= start):
            raise ValueError("Busy intervals must have aware datetimes with start before end.")
        buffered.append((start.astimezone(local_zone) - buffer, end.astimezone(local_zone) + buffer))
    buffered.sort()

    day = local_now.date()
    while day < exam_date:
        work_start = datetime.combine(day, time(9), local_zone)
        work_end = datetime.combine(day, time(21), local_zone)
        candidate = max(work_start, local_now) if day == local_now.date() else work_start
        if candidate < work_end:
            for busy_start, busy_end in buffered:
                if busy_end <= candidate or busy_start >= work_end:
                    continue
                if candidate + duration <= busy_start:
                    break
                candidate = max(candidate, busy_end)
            if candidate + duration <= work_end:
                return candidate, candidate + duration
        day += timedelta(days=1)
    return None
