from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import VALIDATION_ERROR, AppError
from app.core.pagination import paginate
from app.core.permissions import ROLE_LABELS
from app.models.pvz import Pvz
from app.schemas.reports import LoadRowOut, LoadReportResponse, ReportMessage, ReportTotals
from app.services.load_calculator import (
    LoadMessage,
    LoadResult,
    LoadRow,
    calculate_load,
    sort_rows,
)
from app.use_cases.common import resolve_pvz_list, validate_period

OP_TYPES = ("in", "out", "return")


@dataclass
class ReportBuild:
    result: LoadResult
    pvz_list: list[Pvz]
    pvz_map: dict[int, Pvz]
    date_from: date
    date_to: date
    filters: dict[str, Any]


class LoadReportUseCase:
    """UC2 — отчёт «Загрузка ПВЗ» на единственном расчётном сервисе."""

    def __init__(self, db: Session, user: Any):
        self.db = db
        self.user = user

    def build(
        self,
        *,
        date_from: date,
        date_to: date,
        pvz_id: int | None = None,
        region: str | None = None,
        op_type: str | None = None,
    ) -> ReportBuild:
        validate_period(date_from, date_to)
        if op_type and op_type not in OP_TYPES:
            raise AppError(
                VALIDATION_ERROR,
                f"Недопустимый тип операции для фильтра: {op_type}",
                422,
            )
        pvz_list = resolve_pvz_list(self.db, self.user, pvz_id=pvz_id, region=region)
        if not pvz_list:
            result = LoadResult()
            result.recompute_totals()
            result.messages.append(LoadMessage("EMPTY", "Нет ПВЗ по заданным фильтрам"))
        else:
            result = calculate_load(self.db, pvz_list, date_from, date_to, op_type)
        return ReportBuild(
            result=result,
            pvz_list=pvz_list,
            pvz_map={pvz.id: pvz for pvz in pvz_list},
            date_from=date_from,
            date_to=date_to,
            filters={
                "pvz_id": pvz_id,
                "region": region,
                "op_type": op_type,
                "role": getattr(self.user, "role", None),
                "role_label": ROLE_LABELS.get(getattr(self.user, "role", ""), ""),
            },
        )

    def execute(
        self,
        *,
        date_from: date,
        date_to: date,
        pvz_id: int | None = None,
        region: str | None = None,
        op_type: str | None = None,
        page: int = 1,
        page_size: int = 100,
        sort_by: str = "pvz_id",
        order: str = "asc",
    ) -> LoadReportResponse:
        build = self.build(
            date_from=date_from,
            date_to=date_to,
            pvz_id=pvz_id,
            region=region,
            op_type=op_type,
        )
        rows = sort_rows(build.result.rows, sort_by=sort_by, order=order)
        page_rows, total, pages = paginate(rows, page, page_size)
        totals = build.result.totals
        return LoadReportResponse(
            items=[self._row_out(row, build.pvz_map) for row in page_rows],
            total=total,
            page=max(1, page),
            page_size=min(max(1, page_size), 1000),
            pages=pages,
            totals=ReportTotals(
                total_ops=int(totals.get("total_ops") or 0),
                working_hours=int(totals.get("working_hours") or 0),
                avg_load=totals.get("avg_load"),  # type: ignore[arg-type]
                overload_hours=int(totals.get("overload_hours") or 0),
                low_load_hours=int(totals.get("low_load_hours") or 0),
            ),
            messages=[self._message_out(message) for message in build.result.messages],
            period={"date_from": date_from, "date_to": date_to},
            filters=build.filters,
        )

    def all_rows(self, build: ReportBuild) -> list[LoadRow]:
        return sort_rows(build.result.rows)

    def _row_out(self, row: LoadRow, pvz_map: dict[int, Pvz]) -> LoadRowOut:
        pvz = pvz_map.get(row.pvz_id)
        return LoadRowOut(
            pvz_id=row.pvz_id,
            pvz_name=pvz.name if pvz else None,
            region=pvz.region if pvz else None,
            date=row.date,
            hour=row.hour,
            ops=row.ops,
            capacity=row.capacity,
            load=row.load,
            overload=row.overload,
            status=row.status,
        )

    def _message_out(self, message: LoadMessage) -> ReportMessage:
        return ReportMessage(
            code=message.code,
            message=message.message,
            pvz_id=message.pvz_id,
            date=message.date,
        )
