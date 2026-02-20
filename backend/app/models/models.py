"""
SQLAlchemy модели для базы данных АЛЛЕРГИК.
Используется PostGIS для хранения геоданных.
"""
from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime, Text, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column
from geoalchemy2 import Geometry
from app.core.database import Base


class Plant(Base):
    """
    Аллергенное растение из реестра data.mos.ru.
    После ETL и геокодирования DaData.
    """
    __tablename__ = "plants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Исходные данные из data.mos.ru
    source_id: Mapped[str | None] = mapped_column(String(100), index=True)
    species_raw: Mapped[str] = mapped_column(String(200))          # Сырое название породы
    species_normalized: Mapped[str | None] = mapped_column(String(200))  # Нормализованное
    allergen_type: Mapped[str | None] = mapped_column(String(100)) # береза / злаки / полынь / etc
    address_raw: Mapped[str | None] = mapped_column(Text)
    count: Mapped[int] = mapped_column(Integer, default=1)          # Кол-во деревьев в точке

    # Геоданные (PostGIS Point, SRID=4326 = WGS84)
    location: Mapped[object] = mapped_column(Geometry("POINT", srid=4326), nullable=True)

    # Сезон цветения
    bloom_start_month: Mapped[int | None] = mapped_column(Integer)  # 1-12
    bloom_end_month: Mapped[int | None] = mapped_column(Integer)    # 1-12
    bloom_peak_temp: Mapped[float | None] = mapped_column(Float)    # °C при пике цветения

    # Качество данных
    geocoded: Mapped[bool] = mapped_column(Boolean, default=False)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class MowingSchedule(Base):
    """
    График покоса травы из data.mos.ru.
    Полигон участка + периодические даты покоса.
    """
    __tablename__ = "mowing_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[str | None] = mapped_column(String(100))
    area_name: Mapped[str | None] = mapped_column(String(300))
    polygon: Mapped[object] = mapped_column(Geometry("POLYGON", srid=4326), nullable=True)
    mow_dates: Mapped[str | None] = mapped_column(Text)  # JSON-массив дат
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class WeatherSnapshot(Base):
    """
    Снимок погоды для зоны MVP — сохраняется каждые 3 часа.
    """
    __tablename__ = "weather_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)

    temp: Mapped[float | None] = mapped_column(Float)           # °C
    humidity: Mapped[int | None] = mapped_column(Integer)       # %
    wind_speed: Mapped[float | None] = mapped_column(Float)     # м/с
    wind_deg: Mapped[int | None] = mapped_column(Integer)       # градусы (0=N, 90=E)
    weather_code: Mapped[int | None] = mapped_column(Integer)   # код из Яндекс.Погода
    weather_condition: Mapped[str | None] = mapped_column(String(50))  # "clear", "rain", etc.
    w_weather: Mapped[float | None] = mapped_column(Float)      # Рассчитанный коэффициент W


class HexCell(Base):
    """
    H3-гексагон с рассчитанным уровнем опасности P_local.
    Пересчитывается каждые 3 часа Celery-тасом.
    """
    __tablename__ = "hex_cells"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    h3_index: Mapped[str] = mapped_column(String(20), unique=True, index=True)  # H3 cell index
    center: Mapped[object] = mapped_column(Geometry("POINT", srid=4326))
    boundary: Mapped[object] = mapped_column(Geometry("POLYGON", srid=4326))

    # Уровни опасности по типу аллергена
    p_birch: Mapped[float] = mapped_column(Float, default=0.0)    # береза
    p_alder: Mapped[float] = mapped_column(Float, default=0.0)    # ольха
    p_ash: Mapped[float] = mapped_column(Float, default=0.0)      # ясень
    p_grass: Mapped[float] = mapped_column(Float, default=0.0)    # злаковые
    p_wormwood: Mapped[float] = mapped_column(Float, default=0.0) # полынь
    p_ragweed: Mapped[float] = mapped_column(Float, default=0.0)  # амброзия
    p_total: Mapped[float] = mapped_column(Float, default=0.0)    # суммарный

    last_calculated: Mapped[datetime | None] = mapped_column(DateTime)


class UserReport(Base):
    """
    UGC: сообщения пользователей о цветении / покосе.
    Временный вес ×1.8 на 4 часа.
    """
    __tablename__ = "user_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_type: Mapped[str] = mapped_column(String(50))  # "blooming" | "mowing"
    allergen_type: Mapped[str | None] = mapped_column(String(100))
    location: Mapped[object] = mapped_column(Geometry("POINT", srid=4326))
    description: Mapped[str | None] = mapped_column(Text)
    photo_url: Mapped[str | None] = mapped_column(String(500))

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)  # +4 часа от создания
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
