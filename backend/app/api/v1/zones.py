from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_correlation_id, require_roles
from app.core.permissions import ANALYST, GEOANALYST, SUPERVISOR
from app.db.session import get_db
from app.models.user import User
from app.schemas.zones import (
    GeoUpdateRequest,
    GeoUpdateResponse,
    ZoneAnalyzeRequest,
    ZoneAnalyzeResponse,
    ZonesResponse,
)
from app.use_cases.uc5_geo_zones import GeoZonesUseCase

router = APIRouter(prefix="/pvz/zones", tags=["UC5 · Карта зон"])


@router.get("", response_model=ZonesResponse, summary="Точки и радиусы зон обслуживания")
def zones(
    region: str | None = None,
    pvz_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(SUPERVISOR, ANALYST, GEOANALYST)),
) -> ZonesResponse:
    return GeoZonesUseCase(db, user).list_zones(region=region, pvz_id=pvz_id)


@router.post("/analyze", response_model=ZoneAnalyzeResponse, summary="Анализ пересечений зон")
def analyze_zones(
    payload: ZoneAnalyzeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(GEOANALYST)),
) -> ZoneAnalyzeResponse:
    return GeoZonesUseCase(db, user).analyze(payload)


@router.get("/export", summary="Экспорт гео-отчёта CSV/JSON")
def export_zones(
    region: str | None = None,
    pvz_id: int | None = None,
    export_format: str = Query(default="csv", alias="format", pattern="^(csv|json)$"),
    threshold: float = Query(default=settings.geo_overlap_threshold, ge=0.0, le=1.0),
    k: int = Query(default=settings.geo_cluster_k, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(SUPERVISOR, ANALYST, GEOANALYST)),
    correlation_id: str = Depends(get_correlation_id),
) -> Response:
    payload, filename, content_type = GeoZonesUseCase(
        db, user, correlation_id
    ).export(
        region=region,
        pvz_id=pvz_id,
        export_format=export_format,
        threshold=threshold,
        k=k,
    )
    return Response(
        content=payload,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/{pvz_id}/geo", response_model=GeoUpdateResponse, summary="Редактирование геоданных")
def update_geo(
    pvz_id: int,
    payload: GeoUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(GEOANALYST)),
    correlation_id: str = Depends(get_correlation_id),
) -> GeoUpdateResponse:
    return GeoZonesUseCase(db, user, correlation_id).update_geo(pvz_id, payload)
