from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_correlation_id, require_roles
from app.core.errors import FORBIDDEN, NOT_FOUND, AppError
from app.core.pagination import paginate
from app.core.permissions import ANALYST, FINANCE, OPERATOR, PVZ_ADMIN, SUPERVISOR
from app.core.time_utils import local_day_end_exclusive, local_day_start
from app.db.session import get_db
from app.models.problem_row import ProblemRow
from app.models.user import User
from app.schemas.problem_rows import (
    ProblemRowListResponse,
    ProblemRowOut,
    ProblemRowUpdate,
    ProblemRowUpdateResponse,
)
from app.services.audit_service import add_audit
from app.use_cases.common import resolve_pvz_list, validate_period

router = APIRouter(prefix="/problem-rows", tags=["Журнал проблемных строк"])


def _scope_ids(db: Session, user: User) -> list[int] | None:
    if user.role in (OPERATOR, PVZ_ADMIN, SUPERVISOR):
        return [pvz.id for pvz in resolve_pvz_list(db, user)]
    return None


@router.get("", response_model=ProblemRowListResponse)
def list_problem_rows(
    pvz_id: int | None = None,
    code: str | None = None,
    problem_status: str | None = Query(default=None, alias="status"),
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(OPERATOR, PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)
    ),
) -> ProblemRowListResponse:
    if date_from and date_to:
        validate_period(date_from, date_to)
    scope_ids = _scope_ids(db, user)
    stmt = select(ProblemRow)
    if scope_ids is not None:
        stmt = stmt.where(ProblemRow.pvz_id.in_(scope_ids))
    if pvz_id is not None:
        if scope_ids is not None and pvz_id not in scope_ids:
            raise AppError(FORBIDDEN, "Доступ к этому ПВЗ запрещён", 403)
        stmt = stmt.where(ProblemRow.pvz_id == pvz_id)
    if code:
        stmt = stmt.where(ProblemRow.code == code)
    if problem_status:
        stmt = stmt.where(ProblemRow.status == problem_status)
    if date_from:
        stmt = stmt.where(ProblemRow.created_at >= local_day_start(date_from))
    if date_to:
        stmt = stmt.where(ProblemRow.created_at < local_day_end_exclusive(date_to))
    stmt = stmt.order_by(ProblemRow.created_at.desc(), ProblemRow.id.desc())
    rows = list(db.scalars(stmt).all())
    page_rows, total, pages = paginate(rows, page, page_size)
    return ProblemRowListResponse(
        items=[ProblemRowOut.model_validate(row) for row in page_rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.patch("/{row_id}", response_model=ProblemRowUpdateResponse)
def update_problem_row(
    row_id: int,
    payload: ProblemRowUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(ANALYST, FINANCE, PVZ_ADMIN)),
    correlation_id: str = Depends(get_correlation_id),
) -> ProblemRowUpdateResponse:
    row = db.get(ProblemRow, row_id)
    if row is None:
        raise AppError(NOT_FOUND, f"Проблемная строка id={row_id} не найдена", 404)
    if user.role == PVZ_ADMIN and row.pvz_id != user.pvz_id:
        raise AppError(FORBIDDEN, "Доступ к этой строке запрещён", 403)
    old_status = row.status
    row.status = payload.status
    add_audit(
        db,
        user=user,
        entity="problem_row",
        action="update",
        entity_id=row.id,
        pvz_id=row.pvz_id,
        old_values={"status": old_status},
        new_values={"status": row.status},
        correlation_id=correlation_id,
    )
    db.commit()
    db.refresh(row)
    return ProblemRowUpdateResponse(row=ProblemRowOut.model_validate(row))
