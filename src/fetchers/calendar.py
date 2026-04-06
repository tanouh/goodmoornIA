"""
fetchers/calendar.py — Récupère les événements Google Calendar du jour.
Supporte : service account (prod) et OAuth credentials (dev local).
"""
import json
import datetime
from dataclasses import dataclass

import pytz
from google.oauth2 import service_account
from googleapiclient.discovery import build

from src.config import config


@dataclass
class CalendarEvent:
    title: str
    start: str
    end: str
    location: str
    is_all_day: bool

    def time_label(self) -> str:
        return "Toute la journée" if self.is_all_day else f"{self.start} → {self.end}"


def _build_service():
    """Construit le client Google Calendar depuis les credentials JSON."""
    creds_data = json.loads(config.google_credentials_json)
    credentials = service_account.Credentials.from_service_account_info(
        creds_data,
        scopes=["https://www.googleapis.com/auth/calendar.readonly"],
    )
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)


async def fetch_calendar_events() -> list[CalendarEvent]:
    """Retourne les événements du jour (minuit → 23h59) en heure locale."""
    if not config.has_calendar():
        print("[calendar] Pas de credentials Google, module désactivé.")
        return []

    try:
        tz = pytz.timezone(config.timezone)
        today = datetime.date.today()
        time_min = tz.localize(datetime.datetime(today.year, today.month, today.day, 0, 0))
        time_max = tz.localize(datetime.datetime(today.year, today.month, today.day, 23, 59))

        service = _build_service()
        result = service.events().list(
            calendarId=config.google_calendar_id,
            timeMin=time_min.isoformat(),
            timeMax=time_max.isoformat(),
            singleEvents=True,
            orderBy="startTime",
            maxResults=20,
        ).execute()

        events = []
        for item in result.get("items", []):
            start_raw = item["start"]
            end_raw = item["end"]
            is_all_day = "date" in start_raw and "dateTime" not in start_raw

            if is_all_day:
                start_label = end_label = ""
            else:
                start_dt = datetime.datetime.fromisoformat(start_raw["dateTime"]).astimezone(tz)
                end_dt = datetime.datetime.fromisoformat(end_raw["dateTime"]).astimezone(tz)
                start_label = start_dt.strftime("%H:%M")
                end_label = end_dt.strftime("%H:%M")

            events.append(CalendarEvent(
                title=item.get("summary", "Sans titre"),
                start=start_label,
                end=end_label,
                location=item.get("location", ""),
                is_all_day=is_all_day,
            ))

        return events

    except Exception as e:
        print(f"[calendar] Erreur : {e}")
        return []
