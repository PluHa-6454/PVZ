from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import CONFLICT, NOT_FOUND, VALIDATION_ERROR, AppError
from app.core.pagination import paginate
from app.core.permissions import PVZ_ADMIN
from app.core.time_utils import local_day_end_exclusive, local_day_start
from app.models.audit_log import AuditLog
from app.models.cost import Cost
from app.models.tariff import Tariff
from app.schemas.tariffs import (
    CostCreate,
    CostOut,
    CostUpdate,
    TariffCreate,
    TariffOut,
)
from app.services.audit_service import add_audit, model_to_dict
from app.use_cases.common import get_pvz_checked

TARIFF_FIELDS = [
    "valid_from",
    "valid_to",
    "tariff_in",
    "tariff_out",
    "tariff_return",
]
COST_FIELDS = ["name", "kind", "amount", "period_from", "period_to"]


def _decimal(value: float) -> Decimal:
    return Decimal(str(value))


class TariffsCostsUseCase:
    """UC7 — управление тарифами и статьями затрат с историей изменений."""

    def __init__(self, db: Session, user: Any, correlation_id: str = ""):
        self.db = db
        self.user = user
        self.correlation_id = correlation_id

    # --- Тарифы ---
    def list_tariffs(self, pvz_id: int) -> list[TariffOut]:
        get_pvz_checked(self.db, self.user, pvz_id)
        rows = self.db.scalars(
            select(Tariff)
            .where(Tariff.pvz_id == pvz_id)
            .order_by(Tariff.valid_from.desc(), Tariff.id.desc())
        ).all()
        return [TariffOut.model_validate(row) for row in rows]

    def create_tariff(self, pvz_id: int, payload: TariffCreate) -> TariffOut:
        pvz = get_pvz_checked(self.db, self.user, pvz_id)
        valid_from = payload.valid_from
        valid_to = payload.valid_to
        if valid_to is not None and valid_to < valid_from:
            raise AppError(
                VALIDATION_ERROR, "Конец действия тарифа раньше начала", 422
            )
        if min(payload.tariff_in, payload.tariff_out, payload.tariff_return) < 0:
            raise AppError(VALIDATION_ERROR, "Тарифы не могут быть отрицательными", 422)

        existing = list(
            self.db.scalars(
                select(Tariff).where(Tariff.pvz_id == pvz_id).order_by(Tariff.valid_from)
            ).all()
        )
        closed: list[Tariff] = []
        if valid_to is None:
            for tariff in existing:
                if tariff.valid_to is None and tariff.valid_from <= valid_from:
                    if tariff.valid_from >= valid_from:
                        raise AppError(
                            CONFLICT,
                            "Тариф с такой датой начала уже существует",
                            409,
                        )
                    old_to = tariff.valid_to
                    tariff.valid_to = valid_from - timedelta(days=1)
                    if tariff.valid_to < tariff.valid_from:
                        tariff.valid_to = old_to
                        raise AppError(
                            CONFLICT,
                            "Не удалось закрыть предыдущий тариф: пересечение периодов",
                            409,
                        )
                    closed.append(tariff)

        new_end = valid_to or date.max
        for tariff in existing:
            old_end = tariff.valid_to or date.max
            if tariff.valid_from <= new_end and valid_from <= old_end:
                raise AppError(
                    CONFLICT,
                    (
                        "Период нового тарифа пересекается с существующим "
                        f"(id={tariff.id}, {tariff.valid_from}–{tariff.valid_to or '∞'})"
                    ),
                    409,
                    {"tariff_id": tariff.id},
                )

        row = Tariff(
            pvz_id=pvz_id,
            valid_from=valid_from,
            valid_to=valid_to,
            tariff_in=_decimal(payload.tariff_in),
            tariff_out=_decimal(payload.tariff_out),
            tariff_return=_decimal(payload.tariff_return),
            created_by=self.user.id or None,
        )
        self.db.add(row)
        self.db.flush()
        for closed_tariff in closed:
            add_audit(
                self.db,
                user=self.user,
                entity="tariff",
                action="update",
                entity_id=closed_tariff.id,
                pvz_id=pvz_id,
                old_values={"valid_to": None},
                new_values={"valid_to": closed_tariff.valid_to},
                correlation_id=self.correlation_id,
            )
        add_audit(
            self.db,
            user=self.user,
            entity="tariff",
            action="create",
            entity_id=row.id,
            pvz_id=pvz.id,
            new_values=model_to_dict(row, TARIFF_FIELDS),
            correlation_id=self.correlation_id,
        )
        self.db.commit()
        self.db.refresh(row)
        return TariffOut.model_validate(row)

    def tariff_history_rows(self, tariff_id: int) -> list[AuditLog]:
        tariff = self.db.get(Tariff, tariff_id)
        if tariff is None:
            raise AppError(NOT_FOUND, f"Тариф id={tariff_id} не найден", 404)
        get_pvz_checked(self.db, self.user, tariff.pvz_id)
        return list(
            self.db.scalars(
                select(AuditLog)
                .where(AuditLog.entity == "tariff", AuditLog.entity_id == tariff_id)
                .order_by(AuditLog.changed_at.desc())
            ).all()
        )

    # --- Затраты ---
    def list_costs(self, pvz_id: int) -> list[CostOut]:
        get_pvz_checked(self.db, self.user, pvz_id)
        rows = self.db.scalars(
            select(Cost).where(Cost.pvz_id == pvz_id).order_by(Cost.period_from.desc())
        ).all()
        return [CostOut.model_validate(row) for row in rows]

    def create_cost(self, payload: CostCreate) -> CostOut:
        pvz = get_pvz_checked(self.db, self.user, payload.pvz_id)
        if payload.period_to < payload.period_from:
            raise AppError(VALIDATION_ERROR, "Конец периода раньше начала", 422)
        if payload.amount < 0:
            raise AppError(VALIDATION_ERROR, "Затраты не могут быть отрицательными", 422)
        row = Cost(
            pvz_id=pvz.id,
            name=payload.name,
            kind=payload.kind,
            amount=_decimal(payload.amount),
            period_from=payload.period_from,
            period_to=payload.period_to,
        )
        self.db.add(row)
        self.db.flush()
        add_audit(
            self.db,
            user=self.user,
            entity="cost",
            action="create",
            entity_id=row.id,
            pvz_id=pvz.id,
            new_values=model_to_dict(row, COST_FIELDS),
            correlation_id=self.correlation_id,
        )
        self.db.commit()
        self.db.refresh(row)
        return CostOut.model_validate(row)

    def update_cost(self, cost_id: int, payload: CostUpdate) -> CostOut:
        row = self.db.get(Cost, cost_id)
        if row is None:
            raise AppError(NOT_FOUND, f"Статья затрат id={cost_id} не найдена", 404)
        get_pvz_checked(self.db, self.user, row.pvz_id)
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            return CostOut.model_validate(row)
        old_values = model_to_dict(row, COST_FIELDS)
        for field, value in changes.items():
            if value is not None:
                if field == "amount":
                    value = _decimal(value)
                setattr(row, field, value)
        if row.period_to < row.period_from:
            raise AppError(VALIDATION_ERROR, "Конец периода раньше начала", 422)
        if row.amount < 0:
            raise AppError(VALIDATION_ERROR, "Затраты не могут быть отрицательными", 422)
        add_audit(
            self.db,
            user=self.user,
            entity="cost",
            action="update",
            entity_id=row.id,
            pvz_id=row.pvz_id,
            old_values=old_values,
            new_values=model_to_dict(row, COST_FIELDS),
            correlation_id=self.correlation_id,
        )
        self.db.commit()
        self.db.refresh(row)
        return CostOut.model_validate(row)

    def delete_cost(self, cost_id: int) -> None:
        row = self.db.get(Cost, cost_id)
        if row is None:
            raise AppError(NOT_FOUND, f"Статья затрат id={cost_id} не найдена", 404)
        get_pvz_checked(self.db, self.user, row.pvz_id)
        old_values = model_to_dict(row, COST_FIELDS)
        pvz_id = row.pvz_id
        self.db.delete(row)
        add_audit(
            self.db,
            user=self.user,
            entity="cost",
            action="delete",
            entity_id=cost_id,
            pvz_id=pvz_id,
            old_values=old_values,
            correlation_id=self.correlation_id,
        )
        self.db.commit()

    # --- Аудит ---
    def audit_log(
        self,
        *,
        entity: str | None = None,
        action: str | None = None,
        pvz_id: int | None = None,
        user_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[AuditLog], int, int, int]:
        stmt = select(AuditLog)
        if getattr(self.user, "role", None) == PVZ_ADMIN:
            stmt = stmt.where(AuditLog.pvz_id == getattr(self.user, "pvz_id", None))
        elif pvz_id is not None:
            stmt = stmt.where(AuditLog.pvz_id == pvz_id)
        if entity:
            stmt = stmt.where(AuditLog.entity == entity)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        if user_id is not None:
            stmt = stmt.where(AuditLog.user_id == user_id)
        if date_from:
            stmt = stmt.where(AuditLog.changed_at >= local_day_start(date_from))
        if date_to:
            stmt = stmt.where(AuditLog.changed_at < local_day_end_exclusive(date_to))
        stmt = stmt.order_by(AuditLog.changed_at.desc(), AuditLog.id.desc())
        rows = list(self.db.scalars(stmt).all())
        page_rows, total, pages = paginate(rows, page, page_size)
        return page_rows, total, page, pages
