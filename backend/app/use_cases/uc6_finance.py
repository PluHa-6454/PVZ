from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.schemas.finance import FinanceItem, FinanceResponse, FinanceTotals
from app.services.finance_calculator import calculate_finance
from app.use_cases.common import resolve_pvz_list, validate_period


class FinanceUseCase:
    """UC6 — финансовая эффективность ПВЗ."""

    def __init__(self, db: Session, user: Any):
        self.db = db
        self.user = user

    def execute(
        self,
        *,
        date_from: date,
        date_to: date,
        pvz_id: int | None = None,
        region: str | None = None,
    ) -> FinanceResponse:
        validate_period(date_from, date_to)
        pvz_list = resolve_pvz_list(self.db, self.user, pvz_id=pvz_id, region=region)
        rows, totals, warnings = calculate_finance(self.db, pvz_list, date_from, date_to)
        return FinanceResponse(
            period={"date_from": date_from, "date_to": date_to},
            items=[
                FinanceItem(
                    pvz_id=row.pvz_id,
                    pvz_name=row.pvz_name,
                    region=row.region,
                    total_ops=row.total_ops,
                    ops_by_type=row.ops_by_type,
                    tariff_in=row.tariff_in,
                    tariff_out=row.tariff_out,
                    tariff_return=row.tariff_return,
                    revenue=row.revenue,
                    fixed_costs=row.fixed_costs,
                    variable_costs=row.variable_costs,
                    costs=row.costs,
                    margin=row.margin,
                    profitability=row.profitability,
                    roi=row.roi,
                    unprofitable=row.unprofitable,
                    status=row.status,
                    warnings=row.warnings,
                )
                for row in rows
            ],
            totals=FinanceTotals(**totals),
            warnings=warnings,
        )
