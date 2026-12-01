from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.errors import VALIDATION_ERROR, AppError
from app.core.permissions import ANALYST, FINANCE, OPERATOR, PVZ_ADMIN, SUPERVISOR
from app.core.dependencies import require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.kpi import KpiCompareResponse, KpiResponse
from app.use_cases.common import default_period
from app.use_cases.kpi import KpiUseCase

router = APIRouter(prefix="/kpi", tags=["KPI"])


def _period(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    if date_from is None or date_to is None:
        start, end = default_period()
        return date_from or start, date_to or end
    return date_from, date_to


@router.get("", response_model=KpiResponse, summary="Пять метрик успеха")
def kpi(
    date_from: date | None = None,
    date_to: date | None = None,
    pvz_id: int | None = None,
    region: str | None = None,
    peak_hours: str | None = Query(default=None, description="Например: 18,19,20"),
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(OPERATOR, PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)
    ),
) -> KpiResponse:
    start, end = _period(date_from, date_to)
    return KpiUseCase(db, user).execute(
        date_from=start,
        date_to=end,
        pvz_id=pvz_id,
        region=region,
        peak_hours=peak_hours,
    )


@router.get("/compare", response_model=KpiCompareResponse, summary="Сравнение T1 и T2")
def kpi_compare(
    period1_from: date,
    period1_to: date,
    period2_from: date,
    period2_to: date,
    pvz_id: int | None = None,
    region: str | None = None,
    peak_hours: str | None = Query(default=None, description="Например: 18,19,20"),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(SUPERVISOR, ANALYST, FINANCE)),
) -> KpiCompareResponse:
    if period1_from > period1_to or period2_from > period2_to:
        raise AppError(VALIDATION_ERROR, "Некорректный период сравнения", 422)
    return KpiUseCase(db, user).compare(
        period1_from=period1_from,
        period1_to=period1_to,
        period2_from=period2_from,
        period2_to=period2_to,
        pvz_id=pvz_id,
        region=region,
        peak_hours=peak_hours,
    )
