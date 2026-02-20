"""
Интеграция с Яндекс.Погода API.
Резерв: OpenWeatherMap.
"""
import httpx
from datetime import datetime
from app.core.config import get_settings
from app.services.dispersion.calculator import calc_weather_coefficient

settings = get_settings()

YANDEX_WEATHER_URL = "https://api.weather.yandex.ru/v2/forecast"


async def fetch_weather(lat: float, lon: float) -> dict:
    """
    Получает текущую погоду для координат.
    Возвращает стандартизированный dict.
    """
    if not settings.yandex_weather_api_key:
        return _mock_weather()

    headers = {"X-Yandex-API-Key": settings.yandex_weather_api_key}
    params = {"lat": lat, "lon": lon, "limit": 1, "lang": "ru_RU"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(YANDEX_WEATHER_URL, headers=headers, params=params)
            resp.raise_for_status()
            data = resp.json()
            return _parse_yandex_response(data)
        except httpx.HTTPError:
            # Fallback на OpenWeatherMap
            return await _fetch_openweather(lat, lon)


def _parse_yandex_response(data: dict) -> dict:
    fact = data.get("fact", {})
    temp = fact.get("temp", 15)
    humidity = fact.get("humidity", 60)
    wind_speed = fact.get("wind_speed", 3.0)
    wind_dir_str = fact.get("wind_dir", "n")  # n, ne, e, se, s, sw, w, nw
    condition = fact.get("condition", "clear")

    # Конвертируем направление ветра из строки в градусы
    dir_map = {"n": 0, "ne": 45, "e": 90, "se": 135, "s": 180, "sw": 225, "w": 270, "nw": 315}
    wind_deg = dir_map.get(wind_dir_str.lower(), 0)

    w_weather = calc_weather_coefficient(temp, humidity, wind_speed, condition)

    return {
        "temp": temp,
        "humidity": humidity,
        "wind_speed": wind_speed,
        "wind_deg": wind_deg,
        "condition": condition,
        "w_weather": w_weather,
        "recorded_at": datetime.utcnow().isoformat(),
        "source": "yandex",
    }


async def _fetch_openweather(lat: float, lon: float) -> dict:
    """Резервный источник погоды — OpenWeatherMap."""
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"lat": lat, "lon": lon, "appid": "free", "units": "metric"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            temp = data["main"]["temp"]
            humidity = data["main"]["humidity"]
            wind_speed = data["wind"]["speed"]
            wind_deg = data["wind"].get("deg", 0)
            condition = data["weather"][0]["main"] if data.get("weather") else "clear"
            w_weather = calc_weather_coefficient(temp, humidity, wind_speed, condition)
            return {
                "temp": temp, "humidity": humidity,
                "wind_speed": wind_speed, "wind_deg": wind_deg,
                "condition": condition, "w_weather": w_weather,
                "recorded_at": datetime.utcnow().isoformat(),
                "source": "openweather",
            }
        except httpx.HTTPError:
            return _mock_weather()


def _mock_weather() -> dict:
    """Заглушка для разработки без API-ключей."""
    return {
        "temp": 18.0,
        "humidity": 55,
        "wind_speed": 4.0,
        "wind_deg": 225,   # ЮЗ ветер (типично для Москвы)
        "condition": "clear",
        "w_weather": 1.3,
        "recorded_at": datetime.utcnow().isoformat(),
        "source": "mock",
    }
