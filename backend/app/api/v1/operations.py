from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_correlation_id, require_roles
from app.core.errors import VALIDATION_ERROR, AppError
from app.core.pagination import paginate
from app.core.permissions import (
    ANALYST,
    FINANCE,
    OPERATOR,
    PVZ_ADMIN,
    SUPERVISOR,
)
from app.core.time_utils import local_day_end_exclusive, local_day_start
from app.db.session import get_db
from app.models.operation import Operation
from app.models.pvz import Pvz
from app.models.user import User
from app.schemas.operations import (
    OperationCreate,
    OperationCreatedResponse,
    OperationListResponse,
    OperationOut,
)
from app.use_cases.common import resolve_pvz_list, validate_period
from app.use_cases.uc1_register_operation import RegisterOperationUseCase

router = APIRouter(prefix="/operations", tags=["UC1 · Операции ПВЗ"])


@router.post(
    "",
    response_model=OperationCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Зарегистрировать операцию in/out/return",
)
def create_operation(
    payload: OperationCreate,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(OPERATOR, PVZ_ADMIN)),
    correlation_id: str = Depends(get_correlation_id),
) -> OperationCreatedResponse:
    operation, duplicate = RegisterOperationUseCase(db, user, correlation_id).execute(payload)
    if duplicate:
        response.status_code = status.HTTP_200_OK
        message = "Операция с таким op_id уже существует; дубль не создан"
    else:
        message = "Операция зарегистрирована"
    return OperationCreatedResponse(
        operation=OperationOut.model_validate(operation),
        duplicate=duplicate,
        message=message,
        correlation_id=correlation_id,
    )


@router.get(
    "",
    response_model=OperationListResponse,
    summary="Журнал операций с ограничением по роли",
)
def list_operations(
    pvz_id: int | None = None,
    op_type: str | None = Query(default=None, alias="type"),
    op_id_prefix: str | None = Query(default=None, max_length=64),
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(OPERATOR, PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)
    ),
) -> OperationListResponse:
    if op_type and op_type not in ("in", "out", "return"):
        raise AppError(VALIDATION_ERROR, f"Недопустимый тип: {op_type}", 422)
    if date_from and date_to:
        validate_period(date_from, date_to)

    scope_ids: list[int] | None = None
    if user.role in (OPERATOR, PVZ_ADMIN, SUPERVISOR):
        scoped = resolve_pvz_list(db, user, pvz_id=pvz_id)
        scope_ids = [pvz.id for pvz in scoped]
        if not scope_ids:
            return OperationListResponse(items=[], total=0, page=page, page_size=page_size, pages=0)
    elif pvz_id is not None:
        if db.get(Pvz, pvz_id) is None:
            raise AppError("NOT_FOUND", f"ПВЗ с id={pvz_id} не найден", 404)

    stmt = select(Operation)
    if pvz_id is not None:
        stmt = stmt.where(Operation.pvz_id == pvz_id)
    if scope_ids is not None:
        stmt = stmt.where(Operation.pvz_id.in_(scope_ids))
    if op_type:
        stmt = stmt.where(Operation.type == op_type)
    if op_id_prefix:
        stmt = stmt.where(Operation.op_id.startswith(op_id_prefix, autoescape=True))
    if date_from:
        stmt = stmt.where(Operation.ts >= local_day_start(date_from))
    if date_to:
        stmt = stmt.where(Operation.ts < local_day_end_exclusive(date_to))
    stmt = stmt.order_by(Operation.ts.desc(), Operation.id.desc())
    rows = list(db.scalars(stmt).all())
    page_rows, total, pages = paginate(rows, page, page_size)
    return OperationListResponse(
        items=[OperationOut.model_validate(row) for row in page_rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )
