"""
synthesizer.py — Envoie les données brutes à Claude et reçoit le briefing formaté.
"""
import datetime
import pytz

import anthropic

from src.config import config
from src.fetchers.weather import WeatherData
from src.fetchers.news import Article
from src.fetchers.calendar import CalendarEvent
from src.fetchers.transport import TransportAlert


def _build_prompt(
    weather: WeatherData | None,
    events: list[CalendarEvent],
    articles: list[Article],
    alerts: list[TransportAlert],
) -> str:
    """Construit le prompt utilisateur avec toutes les données brutes."""
    tz = pytz.timezone(config.timezone)
    now = datetime.datetime.now(tz)
    date_str = now.strftime("%A %d %B %Y, %H:%M")

    sections = [f"Date et heure : {date_str}\n"]

    # Météo
    if weather:
        w = weather.to_dict()
        sections.append(
            f"MÉTÉO — {w['city']}\n"
            f"  {w['icon']} {w['description']}, {w['temperature']} (ressenti {w['feels_like']})\n"
            f"  Min/Max : {w['min_max']} | Humidité : {w['humidity']} | Vent : {w['wind']}\n"
            f"  Probabilité de pluie : {w['rain_chance']}"
        )
    else:
        sections.append("MÉTÉO — Données indisponibles")

    # Agenda
    if events:
        agenda_lines = ["AGENDA DU JOUR"]
        for e in events:
            loc = f" 📍 {e.location}" if e.location else ""
            agenda_lines.append(f"  • {e.time_label()} — {e.title}{loc}")
        sections.append("\n".join(agenda_lines))
    else:
        sections.append("AGENDA DU JOUR — Aucun événement")

    # Transports
    if alerts:
        transport_lines = ["TRANSPORTS — Perturbations détectées"]
        for a in alerts:
            emoji = "🔴" if a.severity == "critical" else "🟡"
            transport_lines.append(f"  {emoji} {a.line} ({a.source}) : {a.message}")
        sections.append("\n".join(transport_lines))
    elif config.has_transport():
        sections.append("TRANSPORTS — Trafic normal ✅")
    else:
        sections.append("TRANSPORTS — Module non configuré")

    # Actualités
    if articles:
        news_lines = ["ACTUALITÉS"]
        for i, art in enumerate(articles, 1):
            news_lines.append(f"  {i}. [{art.source}] {art.title}")
            if art.description:
                news_lines.append(f"     {art.description[:120]}...")
        sections.append("\n".join(news_lines))
    else:
        sections.append("ACTUALITÉS — Données indisponibles")

    return "\n\n".join(sections)


SYSTEM_PROMPT = """Tu es un assistant personnel bienveillant chargé de préparer un briefing matinal concis et utile.

À partir des données brutes fournies, rédige un briefing en {language} avec ces contraintes :
- Longueur : 200-280 mots maximum (adapté à la lecture rapide sur mobile)
- Format : texte Markdown compatible Telegram (gras **texte**, italique _texte_, pas de #)
- Ton : chaleureux, direct, légèrement personnel — pas robotique
- Structure : commence par une salutation avec la date, puis enchaîne fluidement les sections
- Termine par UNE seule suggestion concrète ou conseil du jour basé sur les données
- Si une donnée est manquante, l'ignorer silencieusement (ne pas mentionner l'absence)
- Mettre en évidence les éléments importants : alertes transport, réunions critiques, météo extrême"""


async def synthesize_briefing(
    weather: WeatherData | None,
    events: list[CalendarEvent],
    articles: list[Article],
    alerts: list[TransportAlert],
) -> str:
    """Appelle Claude et retourne le briefing formaté pour Telegram."""
    client = anthropic.Anthropic(api_key=config.anthropic_api_key)

    user_content = _build_prompt(weather, events, articles, alerts)
    system = SYSTEM_PROMPT.format(language=config.briefing_language)

    try:
        message = client.messages.create(
            model=config.claude_model,
            max_tokens=600,
            system=system,
            messages=[{"role": "user", "content": user_content}],
        )
        return message.content[0].text

    except anthropic.APIError as e:
        print(f"[synthesizer] Erreur Claude API : {e}")
        # Fallback : briefing brut sans synthèse IA
        return f"⚠️ *Briefing brut* (Claude indisponible)\n\n```\n{user_content}\n```"
