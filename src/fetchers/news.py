"""
fetchers/news.py — Récupère les titres d'actualité via NewsAPI.
"""
import httpx
from dataclasses import dataclass
from src.config import config


@dataclass
class Article:
    title: str
    source: str
    url: str
    description: str


async def fetch_news() -> list[Article]:
    """Retourne les N principales actualités du jour."""
    url = "https://newsapi.org/v2/top-headlines"
    params = {
        "country": config.news_country,
        "apiKey": config.news_api_key,
        "pageSize": config.news_max_articles,
        "language": "fr",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        articles = []
        for item in data.get("articles", []):
            if item.get("title") and item["title"] != "[Removed]":
                articles.append(Article(
                    title=item["title"],
                    source=item.get("source", {}).get("name", "Inconnu"),
                    url=item.get("url", ""),
                    description=item.get("description") or "",
                ))

        return articles[: config.news_max_articles]

    except httpx.HTTPError as e:
        print(f"[news] Erreur HTTP : {e}")
        return []
    except Exception as e:
        print(f"[news] Erreur inattendue : {e}")
        return []
