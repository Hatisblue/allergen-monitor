"""
API роутер: тепловая карта пыльцы.
GET /api/v1/heatmap       — GeoJSON FeatureCollection с гексагонами
GET /api/v1/heatmap/meta  — метаданные последнего расчёта
"""
import json
from fastapi import APIRouter, HTTPException, Query
from app.core.redis_client import get_redis

router = APIRouter(prefix="/api/v1/heatmap", tags=["Heatmap"])


@router.get("")
async def get_heatmap(
    allergen: str = Query("total", description="Тип аллергена: total/birch/grass/wormwood/etc"),
):
    """
    Возвращает GeoJSON тепловой карты из Redis-кэша.
    Кэш обновляется каждые 3 часа Celery-тасом.
    """
    redis = await get_redis()

    cache_key = f"heatmap:{allergen}"
    # Если запрашивают конкретный аллерген, но есть только total — отдаём total
    data = await redis.get(cache_key)
    if not data:
        data = await redis.get("heatmap:total")

    if not data:
        # Кэш ещё не прогрет — запускаем расчёт синхронно (первый запуск)
        raise HTTPException(
            status_code=503,
            detail="Тепловая карта ещё не рассчитана. Повторите через 30 секунд.",
        )

    return json.loads(data)


@router.get("/meta")
async def get_heatmap_meta():
    """Метаданные последнего расчёта тепловой карты."""
    redis = await get_redis()
    data = await redis.get("heatmap:meta")
    if not data:
        return {"status": "not_calculated"}
    return json.loads(data)


@router.post("/recalc")
async def trigger_recalc():
    """Принудительный пересчёт тепловой карты (для разработки/тестирования)."""
    from app.tasks.heatmap import recalculate_heatmap
    recalculate_heatmap.delay()
    return {"status": "queued", "message": "Пересчёт запущен в фоне"}
