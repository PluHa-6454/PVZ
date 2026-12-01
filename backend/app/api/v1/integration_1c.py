from __future__ import annotations

from datetime import date, datetime, UTC

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_correlation_id, get_integration_user
from app.core.time_utils import local_day_end_exclusive, local_day_start
from app.db.session import get_db
from app.models.operation import Operation
from app.models.pvz import Pvz
from app.services.audit_service import add_audit
from app.services.csv_exporter import (
    LOAD_1C_HEADERS,
    OPERATIONS_1C_HEADERS,
    load_rows_to_csv,
    rows_to_csv,
)
from app.use_cases.common import default_period, resolve_pvz_list, validate_period
from app.use_cases.uc2_load_report import LoadReportUseCase

router = APIRouter(prefix="/integration/1c", tags=["Интеграция с 1С"])


def _period(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    if date_from is None or date_to is None:
        start, end = default_period(days=14)
        return date_from or start, date_to or end
    return date_from, date_to


@router.get("/operations", summary="Выгрузка операций для 1С (JSON/CSV)")
def export_operations(
    date_from: date | None = None,
    date_to: date | None = None,
    pvz_id: int | None = None,
    region: str | None = None,
    export_format: str = Query(default="json", alias="format", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    user=Depends(get_integration_user),
    correlation_id: str = Depends(get_correlation_id),
):
    start, end = _period(date_from, date_to)
    validate_period(start, end)
    pvz_list = resolve_pvz_list(db, user, pvz_id=pvz_id, region=region)
    pvz_map: dict[int, Pvz] = {pvz.id: pvz for pvz in pvz_list}
    operations: list[Operation] = []
    if pvz_list:
        operations = list(
            db.scalars(
                select(Operation)
                .where(
                    Operation.pvz_id.in_(list(pvz_map)),
                    Operation.ts >= local_day_start(start),
                    Operation.ts < local_day_end_exclusive(end),
                )
                .order_by(Operation.ts, Operation.id)
            ).all()
        )

    items = [
        {
            "op_id": operation.op_id,
            "pvz_id": operation.pvz_id,
            "pvz_name": pvz_map[operation.pvz_id].name,
            "region": pvz_map[operation.pvz_id].region,
            "type": operation.type,
            "ts": operation.ts.astimezone(UTC).isoformat(),
            "quantity": operation.quantity,
            "comment": operation.comment or "",
        }
        for operation in operations
    ]
    add_audit(
        db,
        user=user,
        entity="export",
        action="export",
        pvz_id=pvz_id,
        new_values={
            "format": export_format,
            "report": "1c_operations",
            "date_from": start,
            "date_to": end,
            "region": region,
            "rows": len(items),
        },
        correlation_id=correlation_id,
    )
    db.commit()

    if export_format == "csv":
        csv_text = rows_to_csv(
            OPERATIONS_1C_HEADERS,
            [[item[header] for header in OPERATIONS_1C_HEADERS] for item in items],
        )
        return Response(
            content=csv_text,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="1c_operations_{start}_{end}.csv"'
                )
            },
        )
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "date_from": start.isoformat(),
        "date_to": end.isoformat(),
        "items": items,
        "total": len(items),
    }


@router.get("/load", summary="Выгрузка агрегатов загрузки для 1С (JSON/CSV)")
def export_load(
    date_from: date | None = None,
    date_to: date | None = None,
    pvz_id: int | None = None,
    region: str | None = None,
    export_format: str = Query(default="json", alias="format", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    user=Depends(get_integration_user),
    correlation_id: str = Depends(get_correlation_id),
):
    start, end = _period(date_from, date_to)
    build = LoadReportUseCase(db, user).build(
        date_from=start,
        date_to=end,
        pvz_id=pvz_id,
        region=region,
    )
    rows = build.result.rows
    items = [
        {
            "pvz_id": row.pvz_id,
            "date": row.date.isoformat(),
            "hour": row.hour,
            "ops": row.ops,
            "capacity": row.capacity,
            "load": row.load,
            "overload": row.overload,
            "status": row.status,
        }
        for row in rows
    ]
    add_audit(
        db,
        user=user,
        entity="export",
        action="export",
        pvz_id=pvz_id,
        new_values={
            "format": export_format,
            "report": "1c_load",
            "date_from": start,
            "date_to": end,
            "region": region,
            "rows": len(items),
        },
        correlation_id=correlation_id,
    )
    db.commit()

    if export_format == "csv":
        csv_text = load_rows_to_csv(rows, include_status=True)
        return Response(
            content=csv_text,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="1c_load_{start}_{end}.csv"'
            },
        )
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "date_from": start.isoformat(),
        "date_to": end.isoformat(),
        "fields": LOAD_1C_HEADERS,
        "items": items,
        "total": len(items),
        "messages": [
            {
                "code": message.code,
                "message": message.message,
                "pvz_id": message.pvz_id,
                "date": message.date.isoformat() if message.date else None,
            }
            for message in build.result.messages
        ],
    }
