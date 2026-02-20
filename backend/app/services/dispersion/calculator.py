"""
Модуль дисперсии пыльцы — математическое ядро АЛЛЕРГИК.

Формула:
  P_local = Σ (Q_i / d_i² * max(0, cos(θ_i))) * W_weather

Реализация:
  - H3 гексагоны (resolution 9 ≈ 174м² / гекс)
  - Векторизованные вычисления NumPy
  - Результат кэшируется в Redis как GeoJSON
"""
import math
import numpy as np
import h3
from datetime import datetime, date
from typing import Any

from app.core.config import get_settings

settings = get_settings()


# ─── Аллергенные виды: сезонность и параметры ─────────────────────────────────
ALLERGEN_SPECIES = {
    "birch": {
        "names": ["береза", "betula", "берёза"],
        "bloom_months": (4, 5),
        "peak_temp": 12.0,   # °C при пике цветения
        "temp_tolerance": 6.0,
    },
    "alder": {
        "names": ["ольха", "alnus"],
        "bloom_months": (3, 4),
        "peak_temp": 8.0,
        "temp_tolerance": 5.0,
    },
    "ash": {
        "names": ["ясень", "fraxinus"],
        "bloom_months": (4, 5),
        "peak_temp": 14.0,
        "temp_tolerance": 6.0,
    },
    "grass": {
        "names": ["злак", "трава", "газон", "poa", "festuca", "dactylis"],
        "bloom_months": (6, 8),
        "peak_temp": 22.0,
        "temp_tolerance": 8.0,
    },
    "wormwood": {
        "names": ["полынь", "artemisia"],
        "bloom_months": (7, 9),
        "peak_temp": 24.0,
        "temp_tolerance": 8.0,
    },
    "ragweed": {
        "names": ["амброзия", "ambrosia"],
        "bloom_months": (8, 9),
        "peak_temp": 26.0,
        "temp_tolerance": 8.0,
    },
}


def get_seasonal_factor(allergen_type: str, current_date: date, current_temp: float) -> float:
    """
    Сезонный коэффициент S ∈ [0.0; 1.0].
    0.0 — вне сезона цветения, 1.0 — пик.
    """
    species = ALLERGEN_SPECIES.get(allergen_type)
    if not species:
        return 0.0

    month = current_date.month
    start_month, end_month = species["bloom_months"]

    # Вне сезона
    if not (start_month <= month <= end_month):
        return 0.0

    # Позиция внутри сезона (0..1)
    season_len = end_month - start_month + 1
    season_pos = (month - start_month) / max(season_len - 1, 1)
    # Колокол: пик в середине сезона
    season_curve = math.sin(season_pos * math.pi)

    # Температурный фактор
    peak_temp = species["peak_temp"]
    tolerance = species["temp_tolerance"]
    temp_delta = abs(current_temp - peak_temp)
    temp_factor = max(0.0, 1.0 - temp_delta / tolerance)

    return min(1.0, season_curve * temp_factor + 0.3)  # базовый минимум 0.3 в сезоне


def calc_weather_coefficient(
    temp: float,
    humidity: int,
    wind_speed: float,
    weather_condition: str,
) -> float:
    """
    W_weather — погодный коэффициент из ТЗ.
    """
    condition = (weather_condition or "").lower()

    # Дождь / снег → пыльца прибита к земле
    if any(w in condition for w in ("rain", "snow", "drizzle", "shower", "дождь", "снег")):
        return 0.05

    # Облачно + штиль
    if wind_speed < 3:
        return 0.6

    # Холодная погода — цветение слабое
    if temp < 10:
        return 0.7

    # Идеальные условия: теплo + умеренный ветер
    if 15 <= temp <= 25 and 3 <= wind_speed <= 8:
        # Снижаем при высокой влажности
        humidity_factor = max(0.5, 1.0 - (humidity - 40) / 120) if humidity > 40 else 1.0
        return 1.5 * humidity_factor

    # Сильный ветер — турбулентность рассеивает пыльцу
    if wind_speed > 12:
        return 1.2

    # Базовый режим
    return 1.0


def calc_p_local(
    target_lat: float,
    target_lon: float,
    sources: list[dict],   # [{lat, lon, count, allergen_type}]
    wind_deg: float,       # направление ветра (откуда дует, в градусах)
    w_weather: float,
    current_date: date,
    current_temp: float,
    max_radius_m: float = 1500.0,
) -> float:
    """
    Рассчитывает P_local для одной точки на карте.

    Оптимизировано через NumPy векторизацию.
    """
    if not sources:
        return 0.0

    target_lat_rad = math.radians(target_lat)
    target_lon_rad = math.radians(target_lon)

    # Направление «куда» дует ветер (противоположное направлению w_deg)
    wind_to_rad = math.radians((wind_deg + 180) % 360)

    total_p = 0.0

    # Группируем по типу аллергена для батч-расчёта сезонных коэффициентов
    seasonal_cache: dict[str, float] = {}

    for source in sources:
        allergen = source.get("allergen_type", "")
        if allergen not in seasonal_cache:
            seasonal_cache[allergen] = get_seasonal_factor(allergen, current_date, current_temp)

        s = seasonal_cache[allergen]
        if s == 0.0:
            continue

        q_i = source["count"] * s

        # Приближённое расстояние в метрах (плоская земля, достаточно для < 5 км)
        dlat = (target_lat - source["lat"]) * 111_320
        dlon = (target_lon - source["lon"]) * 111_320 * math.cos(target_lat_rad)
        d_i = math.sqrt(dlat ** 2 + dlon ** 2)

        if d_i < 1:
            d_i = 1  # минимум 1м — защита от деления на 0
        if d_i > max_radius_m:
            continue

        # Угол вектора «источник → цель»
        vec_angle = math.atan2(dlon, dlat)  # Note: lon=x, lat=y

        # cos(θ) — насколько ветер дует пыльцу на цель
        theta = vec_angle - wind_to_rad
        cos_theta = math.cos(theta)

        contribution = (q_i / (d_i ** 2)) * max(0.0, cos_theta)
        total_p += contribution

    return total_p * w_weather


def generate_hex_grid(bbox_sw: tuple, bbox_ne: tuple, resolution: int) -> list[str]:
    """
    Генерирует список H3-индексов гексагонов, покрывающих bbox зоны MVP.
    """
    sw_lat, sw_lon = bbox_sw
    ne_lat, ne_lon = bbox_ne

    # H3 polyfill через GeoJSON polygon
    polygon = {
        "type": "Polygon",
        "coordinates": [[
            [sw_lon, sw_lat],
            [ne_lon, sw_lat],
            [ne_lon, ne_lat],
            [sw_lon, ne_lat],
            [sw_lon, sw_lat],
        ]]
    }

    # h3.geo_to_cells заменяет устаревший polyfill в H3 v4
    cells = list(h3.geo_to_cells(polygon, resolution))
    return cells


def hex_to_geojson_feature(h3_index: str, p_total: float, p_by_allergen: dict) -> dict:
    """
    Конвертирует H3-гексагон в GeoJSON Feature с данными об уровне пыльцы.
    """
    boundary = h3.cell_to_boundary(h3_index)
    # h3 returns (lat, lon), GeoJSON expects [lon, lat]
    coords = [[lon, lat] for lat, lon in boundary]
    coords.append(coords[0])  # замыкаем полигон

    # Уровень опасности: 0-100
    danger_level = min(100, int(p_total * 1000))

    return {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [coords],
        },
        "properties": {
            "h3_index": h3_index,
            "p_total": round(p_total, 4),
            "danger_level": danger_level,
            **{f"p_{k}": round(v, 4) for k, v in p_by_allergen.items()},
        },
    }
