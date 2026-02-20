"""
Geocode API — прокси к DaData для безопасной передачи API-ключа.
POST /api/v1/geocode/suggest
"""
import httpx
from fastapi import APIRouter
from pydantic import BaseModel
from app.core.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/api/v1/geocode", tags=["Geocode"])

DADATA_SUGGEST_URL = "https://suggestions.dadata.ru/suggestions/api/4_1/rs/suggest/address"


class SuggestRequest(BaseModel):
    query: str
    count: int = 5


@router.post("/suggest")
async def suggest_address(req: SuggestRequest):
    """Автодополнение адреса через DaData Suggestions."""
    if not settings.dadata_api_key:
        # Мок для разработки
        return {"suggestions": [
            {"value": "Москва, Хамовники, ул. Льва Толстого, 16", "data": {"geo_lat": "55.7317", "geo_lon": "37.5862"}},
            {"value": "Москва, Хамовники, Комсомольский проспект, 15", "data": {"geo_lat": "55.7290", "geo_lon": "37.5740"}},
        ]}

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Token {settings.dadata_api_key}",
    }

    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.post(
                DADATA_SUGGEST_URL,
                headers=headers,
                json={"query": req.query, "count": req.count, "locations": [{"city": "Москва"}]},
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError:
            return {"suggestions": []}
