from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time_utils import local_day_end_exclusive, local_day_start, to_local
from app.models.cost import Cost
from app.models.operation import Operation
from app.models.pvz import Pvz
from app.models.tariff import Tariff

OP_TYPES = ("in", "out", "return")


@dataclass
class FinanceRow:
    pvz_id: int
    pvz_name: str
    region: str
    total_ops: int = 0
    ops_by_type: dict[str, int] = field(default_factory=lambda: {t: 0 for t in OP_TYPES})
    tariff_in: float | None = None
    tariff_out: float | None = None
    tariff_return: float | None = None
    revenue: float | None = 0.0
    fixed_costs: float = 0.0
    variable_costs: float = 0.0
    costs: float | None = 0.0
    margin: float | None = 0.0
    profitability: float | None = None
    roi: float | None = None
    unprofitable: bool = False
    status: str = "OK"
    warnings: list[str] = field(default_factory=list)


def _rate(tariff: Tariff, op_type: str) -> Decimal:
    if op_type == "in":
        return tariff.tariff_in
    if op_type == "out":
        return tariff.tariff_out
    return tariff.tariff_return


def calculate_finance(
    db: Session,
    pvz_list: list[Pvz],
    date_from: date,
    date_to: date,
) -> tuple[list[FinanceRow], dict[str, object], list[str]]:
    if not pvz_list:
        totals = {
            "revenue": 0.0,
            "costs": 0.0,
            "margin": 0.0,
            "profitability": None,
            "roi": None,
            "total_ops": 0,
            "unprofitable_pvz": 0,
        }
        return [], totals, ["Нет ПВЗ для расчёта"]

    pvz_ids = [pvz.id for pvz in pvz_list]
    start = local_day_start(date_from)
    end = local_day_end_exclusive(date_to)
    operations = db.scalars(
        select(Operation).where(
            Operation.pvz_id.in_(pvz_ids),
            Operation.ts >= start,
            Operation.ts < end,
        )
    ).all()
    tariffs = db.scalars(
        select(Tariff)
        .where(
            Tariff.pvz_id.in_(pvz_ids),
            Tariff.valid_from <= date_to,
        )
        .order_by(Tariff.pvz_id, Tariff.valid_from)
    ).all()
    costs = db.scalars(
        select(Cost).where(
            Cost.pvz_id.in_(pvz_ids),
            Cost.period_from <= date_to,
            Cost.period_to >= date_from,
        )
    ).all()

    ops_by_pvz: dict[int, list[Operation]] = {pvz_id: [] for pvz_id in pvz_ids}
    for operation in operations:
        ops_by_pvz.setdefault(operation.pvz_id, []).append(operation)

    tariffs_by_pvz: dict[int, list[Tariff]] = {pvz_id: [] for pvz_id in pvz_ids}
    for tariff in tariffs:
        if tariff.valid_to is not None and tariff.valid_to < date_from:
            continue
        tariffs_by_pvz.setdefault(tariff.pvz_id, []).append(tariff)

    costs_by_pvz: dict[int, list[Cost]] = {pvz_id: [] for pvz_id in pvz_ids}
    for cost in costs:
        costs_by_pvz.setdefault(cost.pvz_id, []).append(cost)

    rows: list[FinanceRow] = []
    global_warnings: list[str] = []
    for pvz in pvz_list:
        row = FinanceRow(pvz_id=pvz.id, pvz_name=pvz.name, region=pvz.region)
        pvz_ops = ops_by_pvz.get(pvz.id, [])
        pvz_tariffs = tariffs_by_pvz.get(pvz.id, [])
        pvz_costs = costs_by_pvz.get(pvz.id, [])
        row.total_ops = sum(operation.quantity for operation in pvz_ops)
        for operation in pvz_ops:
            row.ops_by_type[operation.type] = (
                row.ops_by_type.get(operation.type, 0) + operation.quantity
            )

        fixed = Decimal("0")
        for cost in pvz_costs:
            if cost.kind != "fixed":
                continue
            overlap_start = max(cost.period_from, date_from)
            overlap_end = min(cost.period_to, date_to)
            overlap_days = max(0, (overlap_end - overlap_start).days + 1)
            total_days = max(1, (cost.period_to - cost.period_from).days + 1)
            fixed += cost.amount * Decimal(overlap_days) / Decimal(total_days)
        variable_rate = sum(
            (cost.amount for cost in pvz_costs if cost.kind == "variable"), Decimal("0")
        )
        row.fixed_costs = float(fixed)
        row.variable_costs = float(variable_rate * row.total_ops)
        row.costs = round(row.fixed_costs + row.variable_costs, 2)

        if not pvz_tariffs:
            row.status = "TARIFFS_MISSING"
            row.revenue = None
            row.margin = None
            row.warnings.append("Тарифы не заданы — расчёт выручки не выполняется")
        else:
            revenue = Decimal("0")
            untariffed = 0
            for operation in pvz_ops:
                local_day = to_local(operation.ts).date()
                tariff = next(
                    (
                        item
                        for item in pvz_tariffs
                        if item.valid_from <= local_day
                        and (item.valid_to is None or item.valid_to >= local_day)
                    ),
                    None,
                )
                if tariff is None:
                    untariffed += operation.quantity
                    continue
                revenue += _rate(tariff, operation.type) * operation.quantity
            row.revenue = round(float(revenue), 2)
            row.margin = round(row.revenue - (row.costs or 0), 2)
            if row.revenue > 0:
                row.profitability = round(row.margin / row.revenue, 4)
            if row.costs and row.costs > 0:
                row.roi = round((row.revenue - row.costs) / row.costs, 4)
            if untariffed:
                row.status = "PARTIAL_TARIFFS"
                row.warnings.append(
                    f"Для {untariffed} операций не найден действующий тариф"
                )
            latest = pvz_tariffs[-1]
            row.tariff_in = float(latest.tariff_in)
            row.tariff_out = float(latest.tariff_out)
            row.tariff_return = float(latest.tariff_return)

        if not pvz_costs:
            if "COSTS_INCOMPLETE" not in row.warnings:
                row.warnings.append(
                    "Статьи затрат не заданы — финансовый расчёт неполный"
                )
            if row.status == "OK":
                row.status = "COSTS_INCOMPLETE"
        if not pvz_ops:
            row.warnings.append(
                "Операции за период отсутствуют: выручка 0, постоянные затраты дают убыток"
            )
            if row.status == "OK":
                row.status = "NO_OPERATIONS"
        if row.margin is not None and row.margin < 0:
            row.unprofitable = True
            row.warnings.append("Маржа отрицательная — точка убыточна")
        if row.margin is None:
            row.unprofitable = False

        rows.append(row)

    revenue_total = sum(row.revenue or 0 for row in rows)
    costs_total = sum(row.costs or 0 for row in rows)
    margin_total = revenue_total - costs_total
    totals = {
        "revenue": round(revenue_total, 2),
        "costs": round(costs_total, 2),
        "margin": round(margin_total, 2),
        "profitability": round(margin_total / revenue_total, 4) if revenue_total else None,
        "roi": round((revenue_total - costs_total) / costs_total, 4) if costs_total else None,
        "total_ops": sum(row.total_ops for row in rows),
        "unprofitable_pvz": sum(1 for row in rows if row.unprofitable),
    }
    missing = [row.pvz_name for row in rows if row.status == "TARIFFS_MISSING"]
    if missing:
        global_warnings.append(f"Тарифы не заданы для ПВЗ: {', '.join(missing)}")
    if any("COSTS_INCOMPLETE" in row.warnings for row in rows):
        global_warnings.append("Не для всех ПВЗ заданы статьи затрат")
    return rows, totals, global_warnings
