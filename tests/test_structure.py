"""
tests/test_structure.py — Vérifie que tous les modules s'importent et que
les dataclasses fonctionnent correctement (sans appels réseau réels).
"""
import pytest
from unittest.mock import patch, AsyncMock


# ── Config ────────────────────────────────────────────────────────────────────

def test_config_raises_on_missing_env(monkeypatch):
    """La config doit lever une erreur claire si une variable obligatoire manque."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")  # vide = manquant

    with pytest.raises(EnvironmentError, match="ANTHROPIC_API_KEY"):
        # On instancie directement une nouvelle Config (sans passer par le singleton)
        from src.config import Config
        Config()


# ── WeatherData ───────────────────────────────────────────────────────────────

def test_weather_data_to_dict():
    from src.fetchers.weather import WeatherData
    w = WeatherData(
        city="Paris",
        temperature=18.4,
        feels_like=17.0,
        temp_min=12.0,
        temp_max=22.0,
        description="Nuageux",
        humidity=72,
        wind_speed=15.0,
        rain_chance=30.0,
        icon="🌤️",
    )
    d = w.to_dict()
    assert d["temperature"] == "18°C"
    assert d["city"] == "Paris"
    assert "%" in d["rain_chance"]


# ── CalendarEvent ─────────────────────────────────────────────────────────────

def test_calendar_event_all_day_label():
    from src.fetchers.calendar import CalendarEvent
    event = CalendarEvent(
        title="Congé", start="", end="", location="", is_all_day=True
    )
    assert event.time_label() == "Toute la journée"


def test_calendar_event_timed_label():
    from src.fetchers.calendar import CalendarEvent
    event = CalendarEvent(
        title="Réunion", start="09:00", end="10:00", location="", is_all_day=False
    )
    assert event.time_label() == "09:00 → 10:00"


# ── Article ───────────────────────────────────────────────────────────────────

def test_article_fields():
    from src.fetchers.news import Article
    a = Article(title="Titre test", source="Le Monde", url="https://...", description="Desc")
    assert a.title == "Titre test"


# ── TransportAlert ────────────────────────────────────────────────────────────

def test_transport_alert_fields():
    from src.fetchers.transport import TransportAlert
    alert = TransportAlert(
        line="RER D", severity="warning", message="Retards", source="SNCF"
    )
    assert alert.severity == "warning"


# ── Prompt building ───────────────────────────────────────────────────────────

def test_build_prompt_with_all_data(monkeypatch):
    """Le prompt doit contenir les sections météo, agenda, transports, news."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123")
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-key")
    monkeypatch.setenv("NEWS_API_KEY", "test-key")

    from src.fetchers.weather import WeatherData
    from src.fetchers.calendar import CalendarEvent
    from src.fetchers.news import Article
    from src.fetchers.transport import TransportAlert
    from src.synthesizer import _build_prompt

    weather = WeatherData("Paris", 20, 19, 15, 24, "Ensoleillé", 60, 10, 5, "☀️")
    events = [CalendarEvent("Stand-up", "09:00", "09:30", "", False)]
    articles = [Article("Titre", "AFP", "https://...", "Résumé")]
    alerts = [TransportAlert("RER D", "warning", "Retards 20 min", "SNCF")]

    prompt = _build_prompt(weather, events, articles, alerts)

    assert "MÉTÉO" in prompt
    assert "Paris" in prompt
    assert "AGENDA" in prompt
    assert "Stand-up" in prompt
    assert "ACTUALITÉS" in prompt
    assert "TRANSPORTS" in prompt
    assert "RER D" in prompt
