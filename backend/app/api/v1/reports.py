from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.dependencies import get_correlation_id, require_roles
from app.core.permissions import (
    ANALYST,
    FINANCE,
    OPERATOR,
    PVZ_ADMIN,
    SUPERVISOR,
)
from app.core.time_utils import date_range
from app.db.session import get_db
from app.models.user import User
from app.schemas.reports import HeatmapCell, HeatmapResponse, LoadReportResponse, RegionSummaryResponse
from app.use_cases.common import default_period, validate_period
from app.use_cases.uc2_load_report import LoadReportUseCase
from app.use_cases.uc3_region_report import RegionReportUseCase
from app.use_cases.uc4_export_csv import ExportLoadCsvUseCase

router = APIRouter(prefix="/reports", tags=["UC2–UC4 · Отчёты и CSV"])


def _period(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    if date_from is None or date_to is None:
        start, end = default_period()
        return date_from or start, date_to or end
    return date_from, date_to


@router.get("/load", response_model=LoadReportResponse, summary="UC2 — отчёт «Загрузка ПВЗ»")
def load_report(
    date_from: date | None = None,
    date_to: date | None = None,
    pvz_id: int | None = None,
    region: str | None = None,
    op_type: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=1000),
    sort_by: str = "pvz_id",
    order: str = Query(default="asc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(OPERATOR, PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)
    ),
) -> LoadReportResponse:
    start, end = _period(date_from, date_to)
    return LoadReportUseCase(db, user).execute(
        date_from=start,
        date_to=end,
        pvz_id=pvz_id,
        region=region,
        op_type=op_type,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
    )


@router.get("/load/heatmap", response_model=HeatmapResponse, summary="Тепловая карта «час × день»")
def load_heatmap(
    date_from: date | None = None,
    date_to: date | None = None,
    pvz_id: int | None = None,
    region: str | None = None,
    op_type: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(OPERATOR, PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)
    ),
) -> HeatmapResponse:
    start, end = _period(date_from, date_to)
    validate_period(start, end, max_days=62)
    build = LoadReportUseCase(db, user).build(
        date_from=start,
        date_to=end,
        pvz_id=pvz_id,
        region=region,
        op_type=op_type,
    )
    cells = [
        HeatmapCell(
            pvz_id=row.pvz_id,
            date=row.date,
            hour=row.hour or 0,
            ops=row.ops,
            capacity=row.capacity,
            load=row.load,
            overload=row.overload,
            status=row.status,
        )
        for row in build.result.rows
        if row.hour is not None
    ]
    all_hours = sorted({row.hour for row in build.result.rows if row.hour is not None})
    all_dates = date_range(start, end)
    return HeatmapResponse(
        cells=cells,
        hours=all_hours,
        dates=all_dates,
        messages=[
            {
                "code": message.code,
                "message": message.message,
                "pvz_id": message.pvz_id,
                "date": message.date,
            }
            for message in build.result.messages
        ],
    )


@router.get(
    "/region/summary",
    response_model=RegionSummaryResponse,
    summary="UC3 — анализ загрузки по региону",
)
def region_summary(
    date_from: date | None = None,
    date_to: date | None = None,
    region: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(SUPERVISOR, ANALYST, FINANCE)),
) -> RegionSummaryResponse:
    start, end = _period(date_from, date_to)
    return RegionReportUseCase(db, user).execute(
        date_from=start, date_to=end, region=region
    )


@router.get("/load/export", summary="UC4 — экспорт отчёта в CSV")
def export_load_csv(
    date_from: date | None = None,
    date_to: date | None = None,
    pvz_id: int | None = None,
    region: str | None = None,
    op_type: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)),
    correlation_id: str = Depends(get_correlation_id),
) -> Response:
    start, end = _period(date_from, date_to)
    csv_text, _rows = ExportLoadCsvUseCase(db, user, correlation_id).execute(
        date_from=start,
        date_to=end,
        pvz_id=pvz_id,
        region=region,
        op_type=op_type,
    )
    filename = f"load_report_{start.isoformat()}_{end.isoformat()}.csv"
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
