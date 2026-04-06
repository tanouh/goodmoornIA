# 🌅 Morning Briefing Bot

Bot Python qui envoie chaque matin un briefing personnalisé via Telegram,
synthétisé par Claude AI à partir de plusieurs sources de données.

## Fonctionnalités

- ☀️ Météo du jour (OpenWeatherMap)
- 📅 Agenda Google Calendar
- 📰 Actualités (NewsAPI)
- 🚇 Perturbations transports (SNCF / IDFM)
- 🤖 Synthèse intelligente via Claude API
- 📱 Livraison via Telegram

## Stack

- Python 3.11+
- GitHub Actions (scheduler gratuit)
- Claude API (Anthropic)
- Telegram Bot API

## Structure

```
morning-briefing/
├── src/
│   ├── main.py              # Point d'entrée
│   ├── config.py            # Config & variables d'env
│   ├── fetchers/
│   │   ├── weather.py       # OpenWeatherMap
│   │   ├── calendar.py      # Google Calendar
│   │   ├── news.py          # NewsAPI
│   │   └── transport.py     # SNCF/IDFM
│   ├── synthesizer.py       # Appel Claude API
│   └── notifier.py          # Envoi Telegram
├── tests/
├── .github/workflows/
│   └── morning_briefing.yml
├── requirements.txt
└── .env.example
```

## Setup

### 1. Cloner & installer

```bash
git clone <repo>
cd morning-briefing
pip install -r requirements.txt
cp .env.example .env
# Remplir .env avec vos clés API
```

### 2. Variables d'environnement

Voir `.env.example` pour la liste complète.

### 3. GitHub Actions

Ajouter les secrets dans Settings → Secrets → Actions :
- `ANTHROPIC_API_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `OPENWEATHER_API_KEY`
- `NEWS_API_KEY`
- `GOOGLE_CREDENTIALS_JSON` (contenu du fichier credentials.json)

### 4. Lancement manuel

```bash
python src/main.py
```

## Obtenir les tokens

- **Telegram** : parler à @BotFather sur Telegram → `/newbot`
- **OpenWeatherMap** : https://openweathermap.org/api (gratuit)
- **NewsAPI** : https://newsapi.org (gratuit 100 req/jour)
- **Claude API** : https://console.anthropic.com
- **Google Calendar** : Google Cloud Console → APIs → Calendar API
