from __future__ import annotations

from datetime import datetime, UTC
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import (
    DUPLICATE_IGNORED,
    INVALID_SCHEDULE,
    INVALID_TYPE,
    NO_SCHEDULE,
    OUT_OF_SCHEDULE,
    UNKNOWN_PVZ,
    AppError,
)
from app.core.permissions import PVZ_ADMIN, OPERATOR
from app.core.time_utils import client_ts_to_utc, to_local
from app.models.operation import Operation
from app.models.problem_row import ProblemRow
from app.models.pvz import Pvz
from app.models.schedule import Schedule
from app.schemas.operations import OperationCreate
from app.services.audit_service import add_audit
from app.use_cases.common import get_pvz_checked

OP_TYPES = ("in", "out", "return")


class RegisterOperationUseCase:
    """UC1 — регистрация операции ПВЗ с валидациями и идемпотентностью."""

    def __init__(self, db: Session, user: Any, correlation_id: str):
        self.db = db
        self.user = user
        self.correlation_id = correlation_id

    def execute(self, payload: OperationCreate) -> tuple[Operation, bool]:
        # 1. Идемпотентность по op_id: повтор не создаёт дубль.
        existing = self.db.scalar(select(Operation).where(Operation.op_id == payload.op_id))
        if existing is not None:
            if self.user.role in (OPERATOR, PVZ_ADMIN) and self.user.pvz_id != existing.pvz_id:
                raise AppError(
                    DUPLICATE_IGNORED,
                    "op_id уже занят операцией другого ПВЗ",
                    409,
                )
            return existing, True

        raw = payload.model_dump(mode="json")

        # 2. ПВЗ существует и доступен роли.
        pvz = self.db.get(Pvz, payload.pvz_id)
        if pvz is None:
            self._reject(
                UNKNOWN_PVZ,
                f"ПВЗ с id={payload.pvz_id} не найден",
                raw=raw,
                pvz_id=None,
            )
        try:
            get_pvz_checked(self.db, self.user, payload.pvz_id)
        except AppError:
            raise

        # 3. Допустимый тип операции.
        if payload.type not in OP_TYPES:
            self._reject(
                INVALID_TYPE,
                f"Недопустимый тип операции: {payload.type}",
                raw=raw,
                pvz_id=pvz.id,
            )

        ts_utc = client_ts_to_utc(payload.ts)
        local_dt = to_local(ts_utc)

        # 4. Расписание на дату (weekday).
        schedule = self.db.scalar(
            select(Schedule).where(
                Schedule.pvz_id == pvz.id,
                Schedule.weekday == local_dt.weekday(),
            )
        )
        if schedule is None:
            self._reject(
                NO_SCHEDULE,
                f"На {local_dt.date().isoformat()} у ПВЗ «{pvz.name}» нет расписания",
                raw=raw,
                pvz_id=pvz.id,
                ts=ts_utc,
            )

        # 5. Корректность расписания: open < close, weekday 0..6.
        if (
            schedule.weekday < 0
            or schedule.weekday > 6
            or schedule.open_time >= schedule.close_time
        ):
            self._reject(
                INVALID_SCHEDULE,
                "Некорректное расписание ПВЗ",
                raw=raw,
                pvz_id=pvz.id,
                ts=ts_utc,
            )

        # 6. Операция попадает в рабочие часы.
        local_time = local_dt.time()
        if not (schedule.open_time <= local_time < schedule.close_time):
            self._reject(
                OUT_OF_SCHEDULE,
                (
                    f"Операция вне рабочих часов: {local_time.strftime('%H:%M')}, "
                    f"расписание {schedule.open_time.strftime('%H:%M')}–"
                    f"{schedule.close_time.strftime('%H:%M')}"
                ),
                raw=raw,
                pvz_id=pvz.id,
                ts=ts_utc,
            )

        # 7. Количество проверено схемой (>= 1), 8. Обязательные поля — схемой.
        operation = Operation(
            op_id=payload.op_id,
            pvz_id=pvz.id,
            type=payload.type,
            ts=ts_utc,
            quantity=payload.quantity,
            comment=payload.comment,
            created_by=self.user.id or None,
        )
        self.db.add(operation)
        try:
            self.db.flush()
        except IntegrityError:
            self.db.rollback()
            existing = self.db.scalar(select(Operation).where(Operation.op_id == payload.op_id))
            if existing is not None:
                return existing, True
            raise

        add_audit(
            self.db,
            user=self.user,
            entity="operation",
            action="create",
            entity_id=operation.id,
            pvz_id=operation.pvz_id,
            new_values={
                "op_id": operation.op_id,
                "type": operation.type,
                "ts": operation.ts,
                "quantity": operation.quantity,
            },
            correlation_id=self.correlation_id,
        )
        self.db.commit()
        self.db.refresh(operation)
        return operation, False

    def _reject(
        self,
        code: str,
        message: str,
        *,
        raw: dict[str, Any],
        pvz_id: int | None,
        ts: datetime | None = None,
    ) -> None:
        row = ProblemRow(
            correlation_id=self.correlation_id,
            raw_payload=raw,
            code=code,
            message=message,
            pvz_id=pvz_id,
            ts=ts.astimezone(UTC) if ts else None,
            status="NEW",
        )
        self.db.add(row)
        self.db.commit()
        raise AppError(
            code,
            message,
            422,
            {
                "problem_row_id": row.id,
                "correlation_id": self.correlation_id,
            },
        )
