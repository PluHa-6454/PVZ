from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError, FORBIDDEN, NOT_FOUND, VALIDATION_ERROR
from app.core.permissions import PVZ_ADMIN, OPERATOR, apply_pvz_scope, scope_region
from app.models.pvz import Pvz

MAX_REPORT_DAYS = 366


def resolve_pvz_list(
    db: Session,
    user: Any,
    *,
    pvz_id: int | None = None,
    region: str | None = None,
) -> list[Pvz]:
    region = scope_region(user, region)
    stmt = select(Pvz)
    stmt = apply_pvz_scope(stmt, user, Pvz)
    if pvz_id is not None:
        stmt = stmt.where(Pvz.id == pvz_id)
    if region:
        stmt = stmt.where(Pvz.region == region)
    stmt = stmt.order_by(Pvz.id)
    result = list(db.scalars(stmt).all())
    if pvz_id is not None and not result:
        exists = db.get(Pvz, pvz_id)
        if exists is None:
            raise AppError(NOT_FOUND, f"ПВЗ с id={pvz_id} не найден", 404)
        raise AppError(FORBIDDEN, "Доступ к этому ПВЗ запрещён", 403)
    return result


def get_pvz_checked(db: Session, user: Any, pvz_id: int) -> Pvz:
    pvz = db.get(Pvz, pvz_id)
    if pvz is None:
        raise AppError(NOT_FOUND, f"ПВЗ с id={pvz_id} не найден", 404)
    if user.role in (OPERATOR, PVZ_ADMIN) and user.pvz_id != pvz.id:
        raise AppError(FORBIDDEN, "Доступ к этому ПВЗ запрещён", 403)
    return pvz


def validate_period(date_from: date, date_to: date, max_days: int = MAX_REPORT_DAYS) -> None:
    if date_from > date_to:
        raise AppError(
            VALIDATION_ERROR,
            "Начало периода не может быть позже конца",
            422,
            {"date_from": str(date_from), "date_to": str(date_to)},
        )
    if (date_to - date_from).days + 1 > max_days:
        raise AppError(
            VALIDATION_ERROR,
            f"Период не должен превышать {max_days} дней",
            422,
        )


def default_period(days: int = 7) -> tuple[date, date]:
    today = date.today()
    return today - timedelta(days=days - 1), today


def row_to_dict(row: Any) -> dict[str, Any]:
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}
