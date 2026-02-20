"""
ETL-модуль: загрузка данных из data.mos.ru.
Датасеты:
  - «Реестр зелёных насаждений» (деревья)
  - «График покоса травы» (полигоны)

Геокодирование адресов — DaData API.
"""
import httpx
import asyncio
from typing import AsyncGenerator
from app.core.config import get_settings
from app.services.dispersion.calculator import ALLERGEN_SPECIES

settings = get_settings()

# ID датасетов на data.mos.ru
DATASET_TREES = 60985        # «Реестр зелёных насаждений»
DATASET_MOWING = 619        # «График покоса травы»

DATA_MOS_BASE = "https://apidata.mos.ru/v1"
DADATA_GEOCODE_URL = "https://cleaner.dadata.ru/api/v1/clean/address"


# ─── Классификатор аллергенов ─────────────────────────────────────────────────
def classify_allergen(species_raw: str) -> str | None:
    """
    Определяет тип аллергена по названию породы дерева.
    Возвращает ключ из ALLERGEN_SPECIES или None если не аллерген.
    """
    s = species_raw.lower().strip()
    for allergen_key, info in ALLERGEN_SPECIES.items():
        if any(name in s for name in info["names"]):
            return allergen_key
    return None  # не аллергенный вид


# ─── Загрузка деревьев ────────────────────────────────────────────────────────
async def fetch_trees_page(
    dataset_id: int,
    skip: int = 0,
    top: int = 500,
) -> list[dict]:
    """Загружает одну страницу реестра деревьев из data.mos.ru."""
    url = f"{DATA_MOS_BASE}/datasets/{dataset_id}/rows"
    params = {
        "$skip": skip,
        "$top": top,
        "api_key": settings.data_mos_api_key or "demo",
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


async def fetch_all_trees_hamovniki() -> AsyncGenerator[dict, None]:
    """
    Итерирует по всем записям реестра деревьев Хамовников.
    Bbox фильтрация применяется после загрузки (API не поддерживает geo-фильтр).
    """
    bbox = settings.mvp_bbox
    sw_lat, sw_lon = bbox["sw"]
    ne_lat, ne_lon = bbox["ne"]

    skip = 0
    page_size = 500

    while True:
        try:
            rows = await fetch_trees_page(DATASET_TREES, skip=skip, top=page_size)
        except Exception as e:
            print(f"[ETL] Ошибка загрузки страницы {skip}: {e}")
            break

        if not rows:
            break

        for row in rows:
            cells = row.get("Cells", {})

            # Пытаемся извлечь координаты напрямую
            lat = _safe_float(cells.get("geoData", {}).get("coordinates", [None, None])[1] if cells.get("geoData") else None)
            lon = _safe_float(cells.get("geoData", {}).get("coordinates", [None, None])[0] if cells.get("geoData") else None)

            # Bbox фильтрация
            if lat and lon:
                if not (sw_lat <= lat <= ne_lat and sw_lon <= lon <= ne_lon):
                    continue

            species = cells.get("NameRus", "") or cells.get("Species", "") or ""
            allergen = classify_allergen(species)

            if allergen is None:
                continue  # Пропускаем не-аллергенные виды

            yield {
                "source_id": str(row.get("global_id", "")),
                "species_raw": species,
                "allergen_type": allergen,
                "address_raw": cells.get("Address", ""),
                "count": int(cells.get("Count", 1) or 1),
                "lat": lat,
                "lon": lon,
            }

        skip += page_size
        if len(rows) < page_size:
            break

        await asyncio.sleep(0.1)  # rate limiting


# ─── Геокодирование через DaData ──────────────────────────────────────────────
async def geocode_address(address: str) -> tuple[float, float] | None:
    """
    Геокодирует адрес через DaData.
    Возвращает (lat, lon) или None если адрес не распознан.
    """
    if not settings.dadata_api_key or not address:
        return None

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Token {settings.dadata_api_key}",
        "X-Secret": settings.dadata_secret_key,
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(
                DADATA_GEOCODE_URL,
                headers=headers,
                json=[address],
            )
            resp.raise_for_status()
            results = resp.json()
            if results and results[0].get("geo_lat"):
                return float(results[0]["geo_lat"]), float(results[0]["geo_lon"])
        except Exception as e:
            print(f"[DaData] Ошибка геокодирования '{address}': {e}")
    return None


# ─── Утилиты ──────────────────────────────────────────────────────────────────
def _safe_float(val) -> float | None:
    try:
        return float(val) if val is not None else None
    except (ValueError, TypeError):
        return None
