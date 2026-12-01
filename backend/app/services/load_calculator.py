from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import NO_SCHEDULE
from app.core.time_utils import date_range, local_day_end_exclusive, local_day_start, to_local
from app.models.operation import Operation
from app.models.pvz import Pvz
from app.models.schedule import Schedule

STATUS_OK = "OK"
STATUS_NO_CAPACITY = "NO_CAPACITY"
STATUS_NO_SCHEDULE = "NO_SCHEDULE"


@dataclass
class LoadRow:
    pvz_id: int
    date: date
    hour: int | None
    ops: int
    capacity: float | None
    load: float | None
    overload: bool
    status: str = STATUS_OK


@dataclass
class LoadMessage:
    code: str
    message: str
    pvz_id: int | None = None
    date: date | None = None


@dataclass
class LoadResult:
    rows: list[LoadRow] = field(default_factory=list)
    messages: list[LoadMessage] = field(default_factory=list)
    totals: dict[str, float | int | None] = field(default_factory=dict)

    def recompute_totals(self) -> None:
        self.totals = compute_totals(self.rows)


def schedule_hours(schedule: Schedule) -> list[int]:
    """Часовые интервалы расписания. Закрытие в 21:00 — последний час 20:00."""
    open_time: time = schedule.open_time
    close_time: time = schedule.close_time
    if open_time >= close_time:
        return []
    last_hour = close_time.hour if close_time.minute > 0 else close_time.hour - 1
    return list(range(open_time.hour, last_hour + 1))


def compute_totals(rows: list[LoadRow]) -> dict[str, float | int | None]:
    working = [row for row in rows if row.load is not None]
    total_ops = sum(row.ops for row in rows)
    avg_load = (sum(row.load for row in working) / len(working)) if working else None
    return {
        "total_ops": total_ops,
        "working_hours": len(working),
        "avg_load": round(avg_load, 4) if avg_load is not None else None,
        "overload_hours": sum(1 for row in working if row.overload),
        "low_load_hours": sum(
            1 for row in working if (row.load or 0) < settings.low_load_threshold
        ),
    }


def calculate_load(
    db: Session,
    pvz_list: list[Pvz],
    date_from: date,
    date_to: date,
    op_type: str | None = None,
) -> LoadResult:
    """Единственная точка расчёта загрузки (A-01).

    Возвращает почасовые строки, включая пустые часы, и явные сообщения
    NO_SCHEDULE / NO_CAPACITY.
    """
    result = LoadResult()
    if not pvz_list or date_from > date_to:
        result.recompute_totals()
        return result

    pvz_ids = [pvz.id for pvz in pvz_list]
    start = local_day_start(date_from)
    end = local_day_end_exclusive(date_to)

    op_stmt = select(Operation).where(
        Operation.pvz_id.in_(pvz_ids),
        Operation.ts >= start,
        Operation.ts < end,
    )
    if op_type:
        op_stmt = op_stmt.where(Operation.type == op_type)
    operations = db.scalars(op_stmt).all()

    aggregated: dict[tuple[int, date, int], int] = defaultdict(int)
    for operation in operations:
        local_dt = to_local(operation.ts)
        aggregated[(operation.pvz_id, local_dt.date(), local_dt.hour)] += operation.quantity

    schedules = db.scalars(select(Schedule).where(Schedule.pvz_id.in_(pvz_ids))).all()
    schedule_map: dict[tuple[int, int], Schedule] = {
        (schedule.pvz_id, schedule.weekday): schedule for schedule in schedules
    }

    days = date_range(date_from, date_to)
    for pvz in pvz_list:
        capacity = pvz.capacity_per_hour
        capacity_warned = False
        for day in days:
            schedule = schedule_map.get((pvz.id, day.weekday()))
            if schedule is None:
                result.messages.append(
                    LoadMessage(
                        code=NO_SCHEDULE,
                        message=f"На {day.isoformat()} у ПВЗ «{pvz.name}» нет расписания",
                        pvz_id=pvz.id,
                        date=day,
                    )
                )
                continue
            if schedule.open_time >= schedule.close_time:
                result.messages.append(
                    LoadMessage(
                        code="INVALID_SCHEDULE",
                        message=f"Некорректное расписание ПВЗ «{pvz.name}» на {day.isoformat()}",
                        pvz_id=pvz.id,
                        date=day,
                    )
                )
                continue
            if capacity is None or capacity <= 0:
                if not capacity_warned:
                    result.messages.append(
                        LoadMessage(
                            code=STATUS_NO_CAPACITY,
                            message=f"Для ПВЗ «{pvz.name}» не задана паспортная ёмкость",
                            pvz_id=pvz.id,
                        )
                    )
                    capacity_warned = True
                for hour in schedule_hours(schedule):
                    result.rows.append(
                        LoadRow(
                            pvz_id=pvz.id,
                            date=day,
                            hour=hour,
                            ops=aggregated.get((pvz.id, day, hour), 0),
                            capacity=None,
                            load=None,
                            overload=False,
                            status=STATUS_NO_CAPACITY,
                        )
                    )
                continue
            for hour in schedule_hours(schedule):
                ops = aggregated.get((pvz.id, day, hour), 0)
                load = ops / capacity
                result.rows.append(
                    LoadRow(
                        pvz_id=pvz.id,
                        date=day,
                        hour=hour,
                        ops=ops,
                        capacity=float(capacity),
                        load=round(load, 4),
                        overload=load > settings.overload_threshold,
                        status=STATUS_OK,
                    )
                )

    result.recompute_totals()
    return result


def sort_rows(
    rows: list[LoadRow],
    sort_by: str = "pvz_id",
    order: str = "asc",
) -> list[LoadRow]:
    allowed = {"pvz_id", "date", "hour", "ops", "capacity", "load", "overload", "status"}
    key = sort_by if sort_by in allowed else "pvz_id"
    reverse = order.lower() == "desc"
    return sorted(
        rows,
        key=lambda row: (
            (getattr(row, key) is None),
            getattr(row, key) if getattr(row, key) is not None else 0,
            row.pvz_id,
            row.date,
            row.hour or 0,
        ),
        reverse=reverse,
    )
