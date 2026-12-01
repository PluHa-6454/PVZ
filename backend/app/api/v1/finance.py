from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.core.permissions import ANALYST, FINANCE, PVZ_ADMIN, SUPERVISOR
from app.db.session import get_db
from app.models.user import User
from app.schemas.finance import FinanceResponse
from app.use_cases.common import default_period
from app.use_cases.uc6_finance import FinanceUseCase

router = APIRouter(prefix="/finance", tags=["UC6 · Финансовая эффективность"])


@router.get("/efficiency", response_model=FinanceResponse, summary="Выручка, затраты, маржа, ROI")
def efficiency(
    date_from: date | None = None,
    date_to: date | None = None,
    pvz_id: int | None = None,
    region: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)),
) -> FinanceResponse:
    if date_from is None or date_to is None:
        start, end = default_period()
        date_from = date_from or start
        date_to = date_to or end
    return FinanceUseCase(db, user).execute(
        date_from=date_from, date_to=date_to, pvz_id=pvz_id, region=region
    )
