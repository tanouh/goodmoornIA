"""
config.py — Chargement et validation des variables d'environnement.
Toute la config du projet passe par ce module.
"""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


def _require(key: str) -> str:
    """Lève une erreur explicite si une variable obligatoire est absente."""
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"Variable d'environnement manquante : {key}\n"
            f"Vérifiez votre fichier .env ou les secrets GitHub Actions."
        )
    return value


def _optional(key: str, default: str = "") -> str:
    return os.getenv(key, default)


@dataclass
class Config:
    # Claude
    anthropic_api_key: str = field(default_factory=lambda: _require("ANTHROPIC_API_KEY"))
    claude_model: str = "claude-sonnet-4-20250514"

    # Telegram
    telegram_bot_token: str = field(default_factory=lambda: _require("TELEGRAM_BOT_TOKEN"))
    telegram_chat_id: str = field(default_factory=lambda: _require("TELEGRAM_CHAT_ID"))

    # Météo
    openweather_api_key: str = field(default_factory=lambda: _require("OPENWEATHER_API_KEY"))
    weather_city: str = field(default_factory=lambda: _optional("WEATHER_CITY", "Paris,FR"))
    weather_units: str = field(default_factory=lambda: _optional("WEATHER_UNITS", "metric"))

    # Actualités
    news_api_key: str = field(default_factory=lambda: _require("NEWS_API_KEY"))
    news_country: str = field(default_factory=lambda: _optional("NEWS_COUNTRY", "fr"))
    news_max_articles: int = field(default_factory=lambda: int(_optional("NEWS_MAX_ARTICLES", "5")))

    # Transports
    sncf_api_key: str = field(default_factory=lambda: _optional("SNCF_API_KEY"))
    idfm_api_key: str = field(default_factory=lambda: _optional("IDFM_API_KEY"))
    transport_lines: list[str] = field(
        default_factory=lambda: [
            l.strip() for l in _optional("TRANSPORT_LINES", "").split(",") if l.strip()
        ]
    )

    # Google Calendar
    google_credentials_json: str = field(
        default_factory=lambda: _optional("GOOGLE_CREDENTIALS_JSON")
    )
    google_calendar_id: str = field(
        default_factory=lambda: _optional("GOOGLE_CALENDAR_ID", "primary")
    )

    # Comportement
    briefing_language: str = field(
        default_factory=lambda: _optional("BRIEFING_LANGUAGE", "français")
    )
    timezone: str = field(default_factory=lambda: _optional("TIMEZONE", "Europe/Paris"))

    def has_transport(self) -> bool:
        return bool(self.sncf_api_key or self.idfm_api_key)

    def has_calendar(self) -> bool:
        return bool(self.google_credentials_json)


# Singleton accessible depuis tous les modules
config = Config()
