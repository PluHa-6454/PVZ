from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.pvz import PvzOut
from app.use_cases.common import resolve_pvz_list

router = APIRouter(prefix="/pvz", tags=["Справочник ПВЗ"])


@router.get("", response_model=list[PvzOut], summary="Список ПВЗ, доступных роли")
def list_pvz(
    region: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[PvzOut]:
    rows = resolve_pvz_list(db, user, region=region)
    return [
        PvzOut(
            id=row.id,
            name=row.name,
            region=row.region,
            address=row.address or "",
            capacity_per_hour=row.capacity_per_hour,
            lat=row.lat,
            lon=row.lon,
            radius_m=row.radius_m,
            geo_complete=row.geo_complete(),
        )
        for row in rows
    ]
