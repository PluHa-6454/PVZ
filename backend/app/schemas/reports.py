from __future__ import annotations

from datetime import date as date_cls

from pydantic import BaseModel, Field


class ReportTotals(BaseModel):
    total_ops: int = 0
    working_hours: int = 0
    avg_load: float | None = None
    overload_hours: int = 0
    low_load_hours: int = 0


class ReportMessage(BaseModel):
    code: str
    message: str
    pvz_id: int | None = None
    date: date_cls | None = None


class LoadRowOut(BaseModel):
    pvz_id: int
    pvz_name: str | None = None
    region: str | None = None
    date: date_cls
    hour: int | None = None
    ops: int = 0
    capacity: float | None = None
    load: float | None = None
    overload: bool = False
    status: str = "OK"


class LoadReportResponse(BaseModel):
    items: list[LoadRowOut]
    total: int
    page: int
    page_size: int
    pages: int
    totals: ReportTotals
    messages: list[ReportMessage] = Field(default_factory=list)
    period: dict[str, date_cls]
    filters: dict[str, object] = Field(default_factory=dict)


class HeatmapCell(BaseModel):
    pvz_id: int
    date: date_cls
    hour: int
    ops: int
    capacity: float | None = None
    load: float | None = None
    overload: bool = False
    status: str = "OK"


class HeatmapResponse(BaseModel):
    cells: list[HeatmapCell]
    hours: list[int]
    dates: list[date_cls]
    messages: list[ReportMessage] = Field(default_factory=list)


class OverloadInterval(BaseModel):
    date: date_cls
    from_hour: int
    to_hour: int
    hours: int


class RegionItem(BaseModel):
    pvz_id: int
    pvz_name: str
    region: str
    total_ops: int
    working_hours: int
    avg_load: float | None = None
    peak_load: float | None = None
    overload_hours: int = 0
    low_load_hours: int = 0
    rank: int = 0
    overload_intervals: list[OverloadInterval] = Field(default_factory=list)


class RegionSummaryResponse(BaseModel):
    region: str
    period: dict[str, date_cls]
    items: list[RegionItem]
    totals: ReportTotals
    messages: list[ReportMessage] = Field(default_factory=list)
