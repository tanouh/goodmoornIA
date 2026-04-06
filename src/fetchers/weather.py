"""
fetchers/weather.py — Récupère les données météo via OpenWeatherMap.
"""
import httpx
from dataclasses import dataclass
from src.config import config


@dataclass
class WeatherData:
    city: str
    temperature: float
    feels_like: float
    temp_min: float
    temp_max: float
    description: str
    humidity: int
    wind_speed: float
    rain_chance: float  # % probabilité pluie (si dispo)
    icon: str           # emoji météo

    def to_dict(self) -> dict:
        return {
            "city": self.city,
            "temperature": f"{self.temperature:.0f}°C",
            "feels_like": f"{self.feels_like:.0f}°C",
            "min_max": f"{self.temp_min:.0f}°C / {self.temp_max:.0f}°C",
            "description": self.description,
            "humidity": f"{self.humidity}%",
            "wind": f"{self.wind_speed:.0f} km/h",
            "rain_chance": f"{self.rain_chance:.0f}%",
            "icon": self.icon,
        }


WEATHER_ICONS = {
    "01": "☀️", "02": "🌤️", "03": "☁️", "04": "☁️",
    "09": "🌧️", "10": "🌦️", "11": "⛈️", "13": "🌨️", "50": "🌫️",
}


async def fetch_weather() -> WeatherData | None:
    """Appelle l'API OpenWeatherMap et retourne les données météo structurées."""
    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {
        "q": config.weather_city,
        "appid": config.openweather_api_key,
        "units": config.weather_units,
        "lang": "fr",
        "cnt": 8,  # 8 tranches de 3h = prévisions sur la journée
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        # On prend la première tranche (conditions actuelles du matin)
        current = data["list"][0]
        # Probabilité de pluie max sur la journée
        rain_chance = max(item.get("pop", 0) for item in data["list"]) * 100

        icon_code = current["weather"][0]["icon"][:2]
        icon_emoji = WEATHER_ICONS.get(icon_code, "🌡️")

        return WeatherData(
            city=data["city"]["name"],
            temperature=current["main"]["temp"],
            feels_like=current["main"]["feels_like"],
            temp_min=min(i["main"]["temp_min"] for i in data["list"]),
            temp_max=max(i["main"]["temp_max"] for i in data["list"]),
            description=current["weather"][0]["description"].capitalize(),
            humidity=current["main"]["humidity"],
            wind_speed=current["wind"]["speed"] * 3.6,  # m/s → km/h
            rain_chance=rain_chance,
            icon=icon_emoji,
        )

    except httpx.HTTPError as e:
        print(f"[weather] Erreur HTTP : {e}")
        return None
    except Exception as e:
        print(f"[weather] Erreur inattendue : {e}")
        return None
