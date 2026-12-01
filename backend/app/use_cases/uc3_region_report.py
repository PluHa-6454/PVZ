from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import VALIDATION_ERROR, AppError
from app.core.permissions import SUPERVISOR
from app.schemas.reports import (
    OverloadInterval,
    RegionItem,
    RegionSummaryResponse,
    ReportMessage,
    ReportTotals,
)
from app.services.load_calculator import LoadRow
from app.use_cases.common import validate_period
from app.use_cases.uc2_load_report import LoadReportUseCase


def _overload_intervals(rows: list[LoadRow]) -> list[OverloadInterval]:
    intervals: list[OverloadInterval] = []
    current_start: int | None = None
    previous_hour: int | None = None
    current_date: date | None = None
    for row in sorted(rows, key=lambda item: (item.date, item.hour or 0)):
        if row.overload and row.hour is not None:
            if current_start is None or current_date != row.date or previous_hour is None or row.hour != previous_hour + 1:
                if current_start is not None and current_date is not None and previous_hour is not None:
                    intervals.append(
                        OverloadInterval(
                            date=current_date,
                            from_hour=current_start,
                            to_hour=previous_hour,
                            hours=previous_hour - current_start + 1,
                        )
                    )
                current_start = row.hour
                current_date = row.date
            previous_hour = row.hour
        else:
            if current_start is not None and current_date is not None and previous_hour is not None:
                intervals.append(
                    OverloadInterval(
                        date=current_date,
                        from_hour=current_start,
                        to_hour=previous_hour,
                        hours=previous_hour - current_start + 1,
                    )
                )
            current_start = None
            previous_hour = None
            current_date = None
    if current_start is not None and current_date is not None and previous_hour is not None:
        intervals.append(
            OverloadInterval(
                date=current_date,
                from_hour=current_start,
                to_hour=previous_hour,
                hours=previous_hour - current_start + 1,
            )
        )
    return intervals


class RegionReportUseCase:
    """UC3 — анализ загрузки по региону и сравнение ПВЗ."""

    def __init__(self, db: Session, user: Any):
        self.db = db
        self.user = user

    def execute(
        self,
        *,
        date_from: date,
        date_to: date,
        region: str | None,
    ) -> RegionSummaryResponse:
        validate_period(date_from, date_to)
        if not region and getattr(self.user, "role", None) != SUPERVISOR:
            raise AppError(VALIDATION_ERROR, "Не указан регион", 422)
        build = LoadReportUseCase(self.db, self.user).build(
            date_from=date_from,
            date_to=date_to,
            region=region,
        )
        region_name = region or getattr(self.user, "region", "") or ""
        grouped: dict[int, list[LoadRow]] = {}
        for row in build.result.rows:
            grouped.setdefault(row.pvz_id, []).append(row)

        items: list[RegionItem] = []
        for pvz in build.pvz_list:
            rows = grouped.get(pvz.id, [])
            working = [row for row in rows if row.load is not None]
            avg_load = (
                round(sum(row.load for row in working) / len(working), 4) if working else None
            )
            peak_load = max((row.load for row in working), default=None)
            items.append(
                RegionItem(
                    pvz_id=pvz.id,
                    pvz_name=pvz.name,
                    region=pvz.region,
                    total_ops=sum(row.ops for row in rows),
                    working_hours=len(working),
                    avg_load=avg_load,
                    peak_load=peak_load,
                    overload_hours=sum(1 for row in working if row.overload),
                    low_load_hours=sum(
                        1 for row in working if (row.load or 0) < 0.3
                    ),
                    overload_intervals=_overload_intervals(rows),
                )
            )
        items.sort(
            key=lambda item: (item.avg_load is None, -(item.avg_load or 0), item.pvz_id)
        )
        for index, item in enumerate(items, start=1):
            item.rank = index

        totals = build.result.totals
        return RegionSummaryResponse(
            region=region_name,
            period={"date_from": date_from, "date_to": date_to},
            items=items,
            totals=ReportTotals(
                total_ops=int(totals.get("total_ops") or 0),
                working_hours=int(totals.get("working_hours") or 0),
                avg_load=totals.get("avg_load"),  # type: ignore[arg-type]
                overload_hours=int(totals.get("overload_hours") or 0),
                low_load_hours=int(totals.get("low_load_hours") or 0),
            ),
            messages=[
                ReportMessage(
                    code=message.code,
                    message=message.message,
                    pvz_id=message.pvz_id,
                    date=message.date,
                )
                for message in build.result.messages
            ],
        )
