"""
notifier.py — Envoie le briefing via Telegram Bot API.
"""
import httpx
from src.config import config


TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


async def send_telegram_message(text: str) -> bool:
    """
    Envoie un message Telegram en Markdown.
    Retourne True si succès, False sinon.
    """
    url = TELEGRAM_API.format(token=config.telegram_bot_token)
    payload = {
        "chat_id": config.telegram_chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(url, json=payload)
            data = response.json()

            if not data.get("ok"):
                # Telegram retourne une erreur applicative
                error = data.get("description", "Erreur inconnue")
                print(f"[notifier] Telegram a refusé le message : {error}")

                # Retry sans Markdown si le problème vient du formatage
                if "parse" in error.lower() or "markdown" in error.lower():
                    print("[notifier] Retry sans Markdown...")
                    payload["parse_mode"] = ""
                    payload["text"] = text.replace("**", "").replace("_", "").replace("`", "")
                    resp2 = await client.post(url, json=payload)
                    return resp2.json().get("ok", False)

                return False

            print(f"[notifier] Message envoyé avec succès (message_id={data['result']['message_id']})")
            return True

    except httpx.TimeoutException:
        print("[notifier] Timeout lors de l'envoi Telegram")
        return False
    except Exception as e:
        print(f"[notifier] Erreur inattendue : {e}")
        return False


async def send_error_notification(error_msg: str) -> None:
    """Envoie une notification d'erreur courte si le briefing a échoué."""
    text = (
        "⚠️ *Morning Briefing — Erreur*\n\n"
        f"Le briefing du jour n'a pas pu être généré.\n"
        f"`{error_msg[:200]}`"
    )
    await send_telegram_message(text)
