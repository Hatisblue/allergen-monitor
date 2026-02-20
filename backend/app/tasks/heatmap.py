"""
Celery задача: периодический пересчёт тепловой карты.
Результат сохраняется в Redis как GeoJSON FeatureCollection.

Redis ключи:
  heatmap:{allergen_type}   — GeoJSON для конкретного аллергена
  heatmap:total             — суммарная тепловая карта
  heatmap:meta              — метаданные (время расчёта, погода)
"""
import json
import asyncio
from datetime import datetime, date
from app.tasks.celery_app import celery_app
from app.core.config import get_settings
from app.services.dispersion.calculator import (
    generate_hex_grid,
    calc_p_local,
    calc_weather_coefficient,
    hex_to_geojson_feature,
    ALLERGEN_SPECIES,
)
from app.services.weather.client import fetch_weather
import redis as sync_redis

settings = get_settings()


def get_sync_redis():
    return sync_redis.from_url(settings.redis_url, decode_responses=True)


@celery_app.task(name="app.tasks.heatmap.recalculate_heatmap")
def recalculate_heatmap():
    """
    Основная задача: пересчитывает P_local для всех H3-гексагонов MVP.
    """
    asyncio.run(_async_recalculate())


async def _async_recalculate():
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy import select, text

    print("[Heatmap] Начинаем пересчёт тепловой карты...")
    start_time = datetime.utcnow()

    # ── Получаем погоду для центра зоны MVP ────────────────────────────────
    bbox = settings.mvp_bbox
    center_lat = (bbox["sw"][0] + bbox["ne"][0]) / 2
    center_lon = (bbox["sw"][1] + bbox["ne"][1]) / 2

    weather = await fetch_weather(center_lat, center_lon)
    w_weather = weather["w_weather"]
    wind_deg = weather["wind_deg"]
    temp = weather["temp"]
    current_date = date.today()

    # ── Загружаем растения из БД ───────────────────────────────────────────
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    sources = []
    async with async_session() as session:
        result = await session.execute(
            text("""
                SELECT
                    allergen_type, count,
                    ST_Y(location::geometry) as lat,
                    ST_X(location::geometry) as lon
                FROM plants
                WHERE location IS NOT NULL
                  AND geocoded = true
                  AND allergen_type IS NOT NULL
            """)
        )
        for row in result:
            sources.append({
                "allergen_type": row.allergen_type,
                "count": row.count,
                "lat": row.lat,
                "lon": row.lon,
            })

    await engine.dispose()

    if not sources:
        print("[Heatmap] Нет данных о растениях в БД. Используем тестовые данные.")
        sources = _get_mock_sources()

    # ── Генерируем гексагоны ──────────────────────────────────────────────
    hex_cells = generate_hex_grid(bbox["sw"], bbox["ne"], settings.h3_resolution)
    print(f"[Heatmap] Гексагонов: {len(hex_cells)}, источников: {len(sources)}")

    # ── Рассчитываем P для каждого гексагона ──────────────────────────────
    import h3
    allergen_types = list(ALLERGEN_SPECIES.keys())

    features_total = []
    hex_pollen_index: dict[str, float] = {}  # для маршрутизатора

    for h3_idx in hex_cells:
        lat, lon = h3.cell_to_latlng(h3_idx)

        p_by_allergen = {}
        for allergen in allergen_types:
            allergen_sources = [s for s in sources if s["allergen_type"] == allergen]
            p = calc_p_local(
                lat, lon, allergen_sources,
                wind_deg, w_weather,
                current_date, temp
            )
            p_by_allergen[allergen] = p

        p_total = sum(p_by_allergen.values())
        hex_pollen_index[h3_idx] = p_total
        features_total.append(hex_to_geojson_feature(h3_idx, p_total, p_by_allergen))

    geojson = {
        "type": "FeatureCollection",
        "features": features_total,
    }

    # ── Сохраняем в Redis ─────────────────────────────────────────────────
    r = get_sync_redis()
    ttl = settings.heatmap_recalc_interval + 600  # +10 мин запас

    r.setex("heatmap:total", ttl, json.dumps(geojson))
    r.setex("heatmap:pollen_index", ttl, json.dumps(hex_pollen_index))
    r.setex("heatmap:meta", ttl, json.dumps({
        "calculated_at": start_time.isoformat(),
        "weather": weather,
        "hex_count": len(hex_cells),
        "sources_count": len(sources),
    }))

    elapsed = (datetime.utcnow() - start_time).total_seconds()
    print(f"[Heatmap] Готово за {elapsed:.1f}с. Гексагонов: {len(hex_cells)}")


def _get_mock_sources() -> list[dict]:
    """Тестовые данные — берёзы в Хамовниках для демо без БД."""
    return [
        {"allergen_type": "birch", "count": 45, "lat": 55.7320, "lon": 37.5810},
        {"allergen_type": "birch", "count": 120, "lat": 55.7280, "lon": 37.5950},  # Нескучный сад
        {"allergen_type": "birch", "count": 85, "lat": 55.7350, "lon": 37.5720},
        {"allergen_type": "grass", "count": 200, "lat": 55.7150, "lon": 37.5560},  # Лужники
        {"allergen_type": "grass", "count": 150, "lat": 55.7250, "lon": 37.5830},
        {"allergen_type": "wormwood", "count": 60, "lat": 55.7400, "lon": 37.5900},
    ]
