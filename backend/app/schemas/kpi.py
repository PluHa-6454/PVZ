from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class KpiMetric(BaseModel):
    name: str
    value: float | None = None
    unit: str = "%"
    target: str
    compliant: bool | None = None
    description: str = ""


class KpiResponse(BaseModel):
    period: dict[str, date]
    filters: dict[str, object] = Field(default_factory=dict)
    peak_hours: list[int]
    working_hours: int = 0
    metrics: list[KpiMetric]
    by_pvz: list[dict[str, object]] = Field(default_factory=list)
    messages: list[dict[str, object]] = Field(default_factory=list)


class KpiCompareResponse(BaseModel):
    period1: dict[str, date]
    period2: dict[str, date]
    metrics1: list[KpiMetric]
    metrics2: list[KpiMetric]
    delta: list[dict[str, object]]
    peak_hours: list[int]
