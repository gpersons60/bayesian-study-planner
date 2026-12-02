from datetime import datetime, timedelta
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]
DURATIONS = {"rest": 0, "light": 1, "moderate": 3, "intense": 5}


def build_study_event(action: str, start: datetime, timezone: str) -> dict | None:
    if action == "rest":
        return None
    if start.tzinfo is None or start.utcoffset() is None:
        raise ValueError("start must include a timezone offset")
    end = start + timedelta(hours=DURATIONS[action])
    return {
        "summary": f"Study session: {action.title()} study",
        "start": {"dateTime": start.isoformat(), "timeZone": timezone},
        "end": {"dateTime": end.isoformat(), "timeZone": timezone},
    }


def calendar_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    token = Path("token.json")
    credentials = Credentials.from_authorized_user_file(token, SCOPES) if token.exists() else None
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            credentials = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            ).run_local_server(port=0)
        token.write_text(credentials.to_json(), encoding="utf-8")
    return build("calendar", "v3", credentials=credentials)


def create_study_event(event: dict | None, calendar_id: str):
    if event is None:
        return None
    return calendar_service().events().insert(calendarId=calendar_id, body=event).execute()
