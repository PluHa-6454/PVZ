from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.services.audit_service import add_audit
from app.services.csv_exporter import load_rows_to_csv
from app.use_cases.uc2_load_report import LoadReportUseCase


class ExportLoadCsvUseCase:
    """UC4 — экспорт отчёта «Загрузка ПВЗ» в CSV."""

    def __init__(self, db: Session, user: Any, correlation_id: str):
        self.db = db
        self.user = user
        self.correlation_id = correlation_id

    def execute(
        self,
        *,
        date_from: date,
        date_to: date,
        pvz_id: int | None = None,
        region: str | None = None,
        op_type: str | None = None,
    ) -> tuple[str, int]:
        build = LoadReportUseCase(self.db, self.user).build(
            date_from=date_from,
            date_to=date_to,
            pvz_id=pvz_id,
            region=region,
            op_type=op_type,
        )
        rows = build.result.rows
        csv_text = load_rows_to_csv(rows)
        exported_rows = sum(1 for row in rows if row.hour is not None)
        add_audit(
            self.db,
            user=self.user,
            entity="export",
            action="export",
            pvz_id=pvz_id,
            new_values={
                "format": "csv",
                "report": "load",
                "date_from": date_from,
                "date_to": date_to,
                "region": region,
                "op_type": op_type,
                "rows": exported_rows,
            },
            correlation_id=self.correlation_id,
        )
        self.db.commit()
        return csv_text, exported_rows
