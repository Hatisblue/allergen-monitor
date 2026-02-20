"""
АЛЛЕРГИК — FastAPI приложение.
Точка входа: uvicorn app.main:app
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.core.config import get_settings
from app.core.redis_client import get_redis, close_redis
from app.api.heatmap import router as heatmap_router
from app.api.route import router as route_router
from app.api.reports import router as reports_router
from app.api.geocode import router as geocode_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / Shutdown события."""
    # Startup
    print("🌿 АЛЛЕРГИК backend запускается...")
    # Прогреть Redis-соединение
    await get_redis()

    # При первом запуске без кэша — запустить расчёт тепловой карты
    redis = await get_redis()
    has_heatmap = await redis.exists("heatmap:total")
    if not has_heatmap:
        print("📊 Кэш тепловой карты пуст — запускаем первичный расчёт...")
        from app.tasks.heatmap import recalculate_heatmap
        recalculate_heatmap.delay()

    yield

    # Shutdown
    await close_redis()
    print("АЛЛЕРГИК backend остановлен.")


app = FastAPI(
    title="АЛЛЕРГИК API",
    description="Гиперлокальный мониторинг аллергенов Москвы",
    version="0.1.0",
    lifespan=lifespan,
    default_response_class=ORJSONResponse,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# ─── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Роутеры ─────────────────────────────────────────────────────────────────
app.include_router(heatmap_router)
app.include_router(route_router)
app.include_router(reports_router)
app.include_router(geocode_router)


@app.get("/api/health")
async def health():
    """Healthcheck endpoint."""
    redis = await get_redis()
    redis_ok = await redis.ping()
    return {
        "status": "ok",
        "redis": "ok" if redis_ok else "error",
        "version": "0.1.0",
    }
