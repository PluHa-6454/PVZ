from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.core.permissions import FINANCE, PVZ_ADMIN
from app.db.session import get_db
from app.models.user import User
from app.schemas.tariffs import AuditLogListResponse, AuditLogOut
from app.use_cases.uc7_tariffs_costs import TariffsCostsUseCase

router = APIRouter(prefix="/audit-log", tags=["Аудит"])


@router.get("", response_model=AuditLogListResponse)
def audit_log(
    entity: str | None = None,
    action: str | None = None,
    pvz_id: int | None = None,
    user_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
) -> AuditLogListResponse:
    rows, total, page, pages = TariffsCostsUseCase(db, user).audit_log(
        entity=entity,
        action=action,
        pvz_id=pvz_id,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return AuditLogListResponse(
        items=[AuditLogOut.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )
