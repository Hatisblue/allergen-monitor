"""
Celery задачи для периодического пересчёта тепловой карты.
Запускается каждые 3 часа (настройка в celery_app.py).
"""
import json
import asyncio
from datetime import datetime, date
from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "allergik",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Europe/Moscow",
    enable_utc=True,
    beat_schedule={
        "recalc-heatmap": {
            "task": "app.tasks.heatmap.recalculate_heatmap",
            "schedule": settings.heatmap_recalc_interval,
        },
        "fetch-weather": {
            "task": "app.tasks.weather_task.update_weather",
            "schedule": 3600,  # каждый час
        },
    },
)
