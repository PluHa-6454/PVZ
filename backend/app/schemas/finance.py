from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class FinanceItem(BaseModel):
    pvz_id: int
    pvz_name: str
    region: str
    total_ops: int
    ops_by_type: dict[str, int] = Field(default_factory=dict)
    tariff_in: float | None = None
    tariff_out: float | None = None
    tariff_return: float | None = None
    revenue: float | None = None
    fixed_costs: float = 0
    variable_costs: float = 0
    costs: float | None = None
    margin: float | None = None
    profitability: float | None = None
    roi: float | None = None
    unprofitable: bool = False
    status: str = "OK"
    warnings: list[str] = Field(default_factory=list)


class FinanceTotals(BaseModel):
    revenue: float = 0
    costs: float = 0
    margin: float = 0
    profitability: float | None = None
    roi: float | None = None
    total_ops: int = 0
    unprofitable_pvz: int = 0


class FinanceResponse(BaseModel):
    period: dict[str, date]
    items: list[FinanceItem]
    totals: FinanceTotals
    warnings: list[str] = Field(default_factory=list)
