"""
main.py — Point d'entrée du Morning Briefing Bot.

Lance la collecte parallèle des données, la synthèse Claude,
et l'envoi du message Telegram.
"""
import asyncio
import sys
import traceback

from src.fetchers.weather import fetch_weather
from src.fetchers.news import fetch_news
from src.fetchers.calendar import fetch_calendar_events
from src.fetchers.transport import fetch_transport_alerts
from src.synthesizer import synthesize_briefing
from src.notifier import send_telegram_message, send_error_notification


async def run() -> None:
    print("🌅 Morning Briefing Bot — démarrage")

    # ── 1. Collecte parallèle ──────────────────────────────────────────────────
    print("📡 Collecte des données en parallèle...")
    weather, events, articles, alerts = await asyncio.gather(
        fetch_weather(),
        fetch_calendar_events(),
        fetch_news(),
        fetch_transport_alerts(),
        return_exceptions=False,  # on laisse les fetchers gérer leurs erreurs
    )

    print(f"  ☀️  Météo         : {'✅' if weather else '❌'}")
    print(f"  📅 Agenda        : {len(events)} événement(s)")
    print(f"  📰 Actualités    : {len(articles)} article(s)")
    print(f"  🚇 Transports    : {len(alerts)} alerte(s)")

    # ── 2. Synthèse Claude ────────────────────────────────────────────────────
    print("\n🤖 Synthèse via Claude...")
    briefing = await synthesize_briefing(weather, events, articles, alerts)
    print(f"  Briefing généré ({len(briefing)} caractères)")

    # ── 3. Envoi Telegram ─────────────────────────────────────────────────────
    print("\n📱 Envoi via Telegram...")
    success = await send_telegram_message(briefing)

    if success:
        print("✅ Briefing envoyé avec succès !")
    else:
        print("❌ Échec de l'envoi Telegram")
        sys.exit(1)


async def main() -> None:
    try:
        await run()
    except EnvironmentError as e:
        # Config manquante — erreur fatale
        print(f"❌ Erreur de configuration : {e}")
        sys.exit(1)
    except Exception as e:
        # Erreur inattendue — notifier via Telegram si possible
        error_detail = traceback.format_exc()
        print(f"❌ Erreur inattendue :\n{error_detail}")
        try:
            await send_error_notification(str(e))
        except Exception:
            pass  # Si même Telegram plante, on abandonne proprement
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
