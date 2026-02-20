"""
API роутер: UGC-отчёты пользователей (цветение / покос).
POST /api/v1/reports     — создать отчёт
GET  /api/v1/reports     — активные отчёты в радиусе
"""
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.database import get_db

router = APIRouter(prefix="/api/v1/reports", tags=["UGC Reports"])

REPORT_TTL_HOURS = 4  # UGC-данные активны 4 часа


class ReportCreate(BaseModel):
    report_type: str = Field(..., pattern="^(blooming|mowing)$")
    allergen_type: str | None = None
    lat: float = Field(..., ge=55.0, le=56.5)
    lon: float = Field(..., ge=37.0, le=38.5)
    description: str | None = None


@router.post("", status_code=201)
async def create_report(report: ReportCreate, db: AsyncSession = Depends(get_db)):
    """
    Создаёт UGC-отчёт. Данные получают вес ×1.8 на 4 часа в модели дисперсии.
    """
    expires_at = datetime.utcnow() + timedelta(hours=REPORT_TTL_HOURS)

    await db.execute(
        text("""
            INSERT INTO user_reports
              (report_type, allergen_type, location, description, expires_at)
            VALUES
              (:rtype, :allergen, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326),
               :desc, :expires)
        """),
        {
            "rtype": report.report_type,
            "allergen": report.allergen_type,
            "lat": report.lat,
            "lon": report.lon,
            "desc": report.description,
            "expires": expires_at,
        }
    )
    await db.commit()
    return {"status": "created", "expires_at": expires_at.isoformat()}


@router.get("")
async def get_reports(
    lat: float = Query(..., ge=55.0, le=56.5),
    lon: float = Query(..., ge=37.0, le=38.5),
    radius_m: int = Query(2000, ge=100, le=10000),
    db: AsyncSession = Depends(get_db),
):
    """
    Возвращает активные UGC-отчёты в радиусе radius_m метров от точки.
    """
    result = await db.execute(
        text("""
            SELECT
                id, report_type, allergen_type,
                ST_Y(location::geometry) as lat,
                ST_X(location::geometry) as lon,
                description, created_at, expires_at
            FROM user_reports
            WHERE is_active = true
              AND expires_at > NOW()
              AND ST_DWithin(
                  location::geography,
                  ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                  :radius
              )
            ORDER BY created_at DESC
        """),
        {"lat": lat, "lon": lon, "radius": radius_m}
    )

    reports = [
        {
            "id": row.id,
            "type": row.report_type,
            "allergen": row.allergen_type,
            "lat": row.lat,
            "lon": row.lon,
            "description": row.description,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "expires_at": row.expires_at.isoformat() if row.expires_at else None,
        }
        for row in result
    ]

    return {"reports": reports, "count": len(reports)}
