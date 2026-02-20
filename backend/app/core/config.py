from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_env: str = "development"
    app_secret_key: str = "dev-secret-key-change-in-prod"
    app_debug: bool = True
    allowed_origins: str = "http://localhost:5173"

    # Database
    database_url: str = "postgresql+asyncpg://allergik:allergik_secret@localhost:5432/allergik"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # External APIs
    yandex_weather_api_key: str = ""
    dadata_api_key: str = ""
    dadata_secret_key: str = ""
    data_mos_api_key: str = ""
    ambee_api_key: str = ""

    # MVP Bbox — Хамовники
    mvp_bbox_sw_lat: float = 55.7200
    mvp_bbox_sw_lon: float = 37.5600
    mvp_bbox_ne_lat: float = 55.7500
    mvp_bbox_ne_lon: float = 37.6000

    # Алгоритм
    h3_resolution: int = 9
    heatmap_recalc_interval: int = 10800  # 3 часа в секундах

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]

    @property
    def mvp_bbox(self) -> dict:
        return {
            "sw": (self.mvp_bbox_sw_lat, self.mvp_bbox_sw_lon),
            "ne": (self.mvp_bbox_ne_lat, self.mvp_bbox_ne_lon),
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
