"""
weather.py
----------
Optional integration with OpenWeatherMap. If OPENWEATHER_API_KEY is not
set in .env, get_weather() simply returns None and the UI hides the
weather widget - this keeps the optional API truly optional.
"""

import os
import requests

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"


def get_weather(city: str):
    if not OPENWEATHER_API_KEY:
        return None

    try:
        resp = requests.get(
            BASE_URL,
            params={"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"},
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "temp": round(data["main"]["temp"]),
            "feels_like": round(data["main"]["feels_like"]),
            "description": data["weather"][0]["description"].title(),
            "humidity": data["main"]["humidity"],
            "icon": data["weather"][0]["icon"],
        }
    except Exception as exc:  # noqa: BLE001
        print(f"[weather.py] Could not fetch weather: {exc}")
        return None
