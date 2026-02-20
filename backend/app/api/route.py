"""
API роутер: маршрутизация с учётом пыльцы.
POST /api/v1/route  — 3 варианта маршрута (fast/balanced/safe)
"""
import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.core.redis_client import get_redis
from app.services.routing.router import find_routes

router = APIRouter(prefix="/api/v1/route", tags=["Routing"])


class RouteRequest(BaseModel):
    origin_lat: float = Field(..., ge=55.0, le=56.5, description="Широта точки отправления")
    origin_lon: float = Field(..., ge=37.0, le=38.5, description="Долгота точки отправления")
    dest_lat: float = Field(..., ge=55.0, le=56.5, description="Широта назначения")
    dest_lon: float = Field(..., ge=37.0, le=38.5, description="Долгота назначения")
    allergen: str = Field("total", description="Тип аллергена: total/birch/grass/wormwood")


class RouteResponse(BaseModel):
    routes: list[dict]
    weather_info: dict | None = None


@router.post("", response_model=RouteResponse)
async def calculate_routes(req: RouteRequest):
    """
    Рассчитывает 3 варианта маршрута:
    - fast: кратчайший маршрут (α=0)
    - balanced: баланс длины и пыльцы (α=1)
    - safe: минимальная пыльца (α=2)
    """
    redis = await get_redis()

    # Загружаем pollen index из кэша
    pollen_data = await redis.get("heatmap:pollen_index")
    if not pollen_data:
        raise HTTPException(
            status_code=503,
            detail="Данные о пыльце не готовы. Повторите через 30 секунд.",
        )

    hex_pollen: dict[str, float] = json.loads(pollen_data)

    try:
        routes = await find_routes(
            req.origin_lat, req.origin_lon,
            req.dest_lat, req.dest_lon,
            hex_pollen,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка построения маршрута: {str(e)}")

    if not routes:
        raise HTTPException(status_code=404, detail="Маршрут не найден в пределах зоны MVP")

    # Метаданные погоды
    meta_data = await redis.get("heatmap:meta")
    weather_info = json.loads(meta_data).get("weather") if meta_data else None

    return RouteResponse(routes=routes, weather_info=weather_info)
