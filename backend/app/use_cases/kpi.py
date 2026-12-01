from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.schemas.kpi import KpiCompareResponse, KpiMetric, KpiResponse
from app.services.kpi_calculator import calculate_kpi, kpi_by_pvz
from app.use_cases.uc2_load_report import LoadReportUseCase


def _parse_peak_hours(value: str | None) -> list[int]:
    if not value:
        return settings.peak_hour_list
    hours: list[int] = []
    for chunk in value.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            hour = int(chunk)
        except ValueError:
            continue
        if 0 <= hour <= 23:
            hours.append(hour)
    return sorted(set(hours)) or settings.peak_hour_list


class KpiUseCase:
    """KPI из пяти метрик успеха; пригоден для сравнения T1/T2."""

    def __init__(self, db: Session, user: Any):
        self.db = db
        self.user = user

    def _build(
        self,
        *,
        date_from: date,
        date_to: date,
        pvz_id: int | None,
        region: str | None,
        peak_hours: list[int],
    ) -> KpiResponse:
        build = LoadReportUseCase(self.db, self.user).build(
            date_from=date_from,
            date_to=date_to,
            pvz_id=pvz_id,
            region=region,
        )
        metrics = calculate_kpi(build.result.rows, peak_hours=peak_hours)
        names = {pvz.id: pvz.name for pvz in build.pvz_list}
        return KpiResponse(
            period={"date_from": date_from, "date_to": date_to},
            filters={
                "pvz_id": pvz_id,
                "region": region,
                "role": getattr(self.user, "role", None),
            },
            peak_hours=peak_hours,
            working_hours=sum(1 for row in build.result.rows if row.load is not None),
            metrics=[KpiMetric(**metric) for metric in metrics],
            by_pvz=kpi_by_pvz(build.result.rows, names, peak_hours),
            messages=[
                {
                    "code": message.code,
                    "message": message.message,
                    "pvz_id": message.pvz_id,
                    "date": message.date.isoformat() if message.date else None,
                }
                for message in build.result.messages
            ],
        )

    def execute(
        self,
        *,
        date_from: date,
        date_to: date,
        pvz_id: int | None = None,
        region: str | None = None,
        peak_hours: str | None = None,
    ) -> KpiResponse:
        return self._build(
            date_from=date_from,
            date_to=date_to,
            pvz_id=pvz_id,
            region=region,
            peak_hours=_parse_peak_hours(peak_hours),
        )

    def compare(
        self,
        *,
        period1_from: date,
        period1_to: date,
        period2_from: date,
        period2_to: date,
        pvz_id: int | None = None,
        region: str | None = None,
        peak_hours: str | None = None,
    ) -> KpiCompareResponse:
        hours = _parse_peak_hours(peak_hours)
        first = self._build(
            date_from=period1_from,
            date_to=period1_to,
            pvz_id=pvz_id,
            region=region,
            peak_hours=hours,
        )
        second = self._build(
            date_from=period2_from,
            date_to=period2_to,
            pvz_id=pvz_id,
            region=region,
            peak_hours=hours,
        )
        first_by_name = {metric.name: metric for metric in first.metrics}
        delta: list[dict[str, object]] = []
        for metric in second.metrics:
            old = first_by_name.get(metric.name)
            old_value = old.value if old else None
            delta.append(
                {
                    "name": metric.name,
                    "value1": old_value,
                    "value2": metric.value,
                    "delta": (
                        round(metric.value - old_value, 2)
                        if metric.value is not None and old_value is not None
                        else None
                    ),
                }
            )
        return KpiCompareResponse(
            period1={"date_from": period1_from, "date_to": period1_to},
            period2={"date_from": period2_from, "date_to": period2_to},
            metrics1=first.metrics,
            metrics2=second.metrics,
            delta=delta,
            peak_hours=hours,
        )
