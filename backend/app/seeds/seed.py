from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta, UTC
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.time_utils import local_tz
from app.db.session import SessionLocal
from app.models.cost import Cost
from app.models.operation import Operation
from app.models.problem_row import ProblemRow
from app.models.pvz import Pvz
from app.models.schedule import Schedule
from app.models.tariff import Tariff
from app.models.user import User

DEMO_PASSWORD = "Passw0rd!"

PVZ_SEED = [
    {
        "name": "ПВЗ Москва-1",
        "region": "Москва",
        "address": "г. Москва, ул. Тверская, 12",
        "capacity_per_hour": 12,
        "lat": 55.7649,
        "lon": 37.6055,
        "radius_m": 1200,
        "open": (9, 0),
        "close": (21, 0),
        "closed_weekday": None,
        "base_load": 1.0,
    },
    {
        "name": "ПВЗ Москва-2",
        "region": "Москва",
        "address": "г. Москва, ул. Арбат, 24",
        "capacity_per_hour": 10,
        "lat": 55.7620,
        "lon": 37.6030,
        "radius_m": 1000,
        "open": (9, 0),
        "close": (21, 0),
        "closed_weekday": None,
        "base_load": 1.25,
    },
    {
        "name": "ПВЗ Москва-3",
        "region": "Москва",
        "address": "г. Москва, Ленинский пр-т, 55",
        "capacity_per_hour": 8,
        "lat": 55.7660,
        "lon": 37.6070,
        "radius_m": 900,
        "open": (10, 0),
        "close": (20, 0),
        "closed_weekday": 6,
        "base_load": 1.45,
    },
    {
        "name": "ПВЗ Москва-4",
        "region": "Москва",
        "address": "г. Москва, ул. Профсоюзная, 101",
        "capacity_per_hour": 16,
        "lat": 55.7680,
        "lon": 37.6040,
        "radius_m": 1500,
        "open": (9, 0),
        "close": (22, 0),
        "closed_weekday": None,
        "base_load": 0.85,
    },
    {
        "name": "ПВЗ Москва-5",
        "region": "Москва",
        "address": "г. Москва, ш. Энтузиастов, 31",
        "capacity_per_hour": 10,
        "lat": None,
        "lon": None,
        "radius_m": None,
        "open": (9, 0),
        "close": (21, 0),
        "closed_weekday": None,
        "base_load": 0.95,
    },
    {
        "name": "ПВЗ Санкт-Петербург-1",
        "region": "Санкт-Петербург",
        "address": "г. Санкт-Петербург, Невский пр-т, 88",
        "capacity_per_hour": 14,
        "lat": 59.9311,
        "lon": 30.3609,
        "radius_m": 1400,
        "open": (9, 0),
        "close": (21, 0),
        "closed_weekday": None,
        "base_load": 1.1,
    },
    {
        "name": "ПВЗ Санкт-Петербург-2",
        "region": "Санкт-Петербург",
        "address": "г. Санкт-Петербург, Лиговский пр-т, 50",
        "capacity_per_hour": 11,
        "lat": 59.9270,
        "lon": 30.3550,
        "radius_m": 1100,
        "open": (9, 0),
        "close": (21, 0),
        "closed_weekday": None,
        "base_load": 1.3,
    },
    {
        "name": "ПВЗ Санкт-Петербург-3",
        "region": "Санкт-Петербург",
        "address": "г. Санкт-Петербург, Московский пр-т, 150",
        "capacity_per_hour": 9,
        "lat": 59.9280,
        "lon": 30.3580,
        "radius_m": 800,
        "open": (10, 0),
        "close": (20, 0),
        "closed_weekday": 0,
        "base_load": 0.9,
    },
    {
        "name": "ПВЗ Санкт-Петербург-4",
        "region": "Санкт-Петербург",
        "address": "г. Санкт-Петербург, пр-т Просвещения, 40",
        "capacity_per_hour": 8,
        "lat": 60.0400,
        "lon": 30.3300,
        "radius_m": None,
        "open": (9, 0),
        "close": (21, 0),
        "closed_weekday": None,
        "base_load": 1.0,
    },
    {
        "name": "ПВЗ Санкт-Петербург-5",
        "region": "Санкт-Петербург",
        "address": "г. Санкт-Петербург, ул. Савушкина, 119",
        "capacity_per_hour": 13,
        "lat": 59.9860,
        "lon": 30.2900,
        "radius_m": 1300,
        "open": (9, 0),
        "close": (21, 0),
        "closed_weekday": None,
        "base_load": 0.75,
    },
]

USERS_SEED = [
    ("operator1", "operator", "ПВЗ Москва-1", "Москва"),
    ("pvz_admin1", "pvz_admin", "ПВЗ Москва-1", "Москва"),
    ("supervisor_msk", "supervisor", None, "Москва"),
    ("supervisor_spb", "supervisor", None, "Санкт-Петербург"),
    ("analyst", "analyst", None, None),
    ("finance", "finance", None, None),
    ("geoanalyst", "geoanalyst", None, None),
]


def _get_or_create_pvz(db: Session, data: dict) -> Pvz:
    pvz = db.scalar(select(Pvz).where(Pvz.name == data["name"]))
    if pvz is not None:
        # Seed идемпотентен и синхронизирует справочные поля при повторном запуске.
        pvz.region = data["region"]
        pvz.address = data["address"]
        pvz.capacity_per_hour = data["capacity_per_hour"]
        pvz.lat = data["lat"]
        pvz.lon = data["lon"]
        pvz.radius_m = data["radius_m"]
        return pvz
    pvz = Pvz(
        name=data["name"],
        region=data["region"],
        address=data["address"],
        capacity_per_hour=data["capacity_per_hour"],
        lat=data["lat"],
        lon=data["lon"],
        radius_m=data["radius_m"],
    )
    db.add(pvz)
    db.flush()
    return pvz


def _ensure_schedules(db: Session, pvz: Pvz, data: dict) -> None:
    existing = db.scalar(
        select(Schedule.id).where(Schedule.pvz_id == pvz.id).limit(1)
    )
    if existing is not None:
        return
    for weekday in range(7):
        if weekday == data["closed_weekday"]:
            continue
        db.add(
            Schedule(
                pvz_id=pvz.id,
                weekday=weekday,
                open_time=time(*data["open"]),
                close_time=time(*data["close"]),
            )
        )


def _ensure_users(db: Session, pvz_by_name: dict[str, Pvz]) -> dict[str, User]:
    users: dict[str, User] = {}
    for username, role, pvz_name, region in USERS_SEED:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            user = User(
                username=username,
                password_hash=hash_password(DEMO_PASSWORD),
                role=role,
                pvz_id=pvz_by_name[pvz_name].id if pvz_name else None,
                region=region,
                is_active=True,
            )
            db.add(user)
            db.flush()
        users[username] = user
    return users


def _ensure_tariffs(db: Session, pvz: Pvz, period_start: date) -> None:
    existing = db.scalar(
        select(Tariff.id).where(Tariff.pvz_id == pvz.id).limit(1)
    )
    if existing is not None:
        return
    db.add(
        Tariff(
            pvz_id=pvz.id,
            valid_from=period_start - timedelta(days=60),
            valid_to=period_start - timedelta(days=15),
            tariff_in=Decimal("12.00"),
            tariff_out=Decimal("15.00"),
            tariff_return=Decimal("8.00"),
        )
    )
    db.add(
        Tariff(
            pvz_id=pvz.id,
            valid_from=period_start - timedelta(days=14),
            valid_to=None,
            tariff_in=Decimal("14.00"),
            tariff_out=Decimal("18.00"),
            tariff_return=Decimal("9.50"),
        )
    )


def _ensure_costs(db: Session, pvz: Pvz, period_start: date, period_end: date) -> None:
    existing = db.scalar(select(Cost.id).where(Cost.pvz_id == pvz.id).limit(1))
    if existing is not None:
        return
    db.add(
        Cost(
            pvz_id=pvz.id,
            name="Аренда и коммунальные расходы",
            kind="fixed",
            amount=Decimal("40000.00"),
            period_from=period_start - timedelta(days=30),
            period_to=period_end + timedelta(days=30),
        )
    )
    db.add(
        Cost(
            pvz_id=pvz.id,
            name="Переменные расходы на операцию",
            kind="variable",
            amount=Decimal("3.50"),
            period_from=period_start - timedelta(days=30),
            period_to=period_end + timedelta(days=30),
        )
    )


def _operation_hours(open_hour: int, close_hour: int) -> list[int]:
    return list(range(open_hour, close_hour))


def _hour_volume(hour: int, base_load: float, second_week: bool, rng: random.Random) -> int:
    if hour < 10:
        base = 1
    elif hour < 12:
        base = 2
    elif hour < 15:
        base = 3
    elif hour < 17:
        base = 2
    elif hour < 18:
        base = 3
    elif hour < 21:
        base = 6
    else:
        base = 2
    multiplier = base_load * (1.3 if second_week else 1.0)
    expected = max(0.2, base * multiplier)
    value = int(expected) + (1 if rng.random() < (expected - int(expected)) else 0)
    if rng.random() < 0.15:
        value = max(0, value - 1)
    return value


def _ensure_operations(
    db: Session,
    pvz_records: list[tuple[Pvz, dict]],
    users: dict[str, User],
    period_start: date,
    period_end: date,
) -> int:
    existing_ids = set(
        db.scalars(
            select(Operation.op_id).where(Operation.op_id.like("seed-%"))
        ).all()
    )
    rng = random.Random(42)
    operator_id = users["operator1"].id
    created = 0
    second_week_start = period_end - timedelta(days=6)
    for pvz, data in pvz_records:
        open_hour = data["open"][0]
        close_hour = data["close"][0]
        for offset in range((period_end - period_start).days + 1):
            day = period_start + timedelta(days=offset)
            if day.weekday() == data["closed_weekday"]:
                continue
            second_week = day >= second_week_start
            for hour in _operation_hours(open_hour, close_hour):
                volume = _hour_volume(hour, data["base_load"], second_week, rng)
                for index in range(volume):
                    op_id = f"seed-{pvz.id}-{day.isoformat()}-{hour}-{index}"
                    # Случайные значения вычисляются всегда, чтобы порядок RNG
                    # не зависел от уже загруженных строк (идемпотентность seed).
                    minute = rng.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
                    op_type = rng.choices(
                        ["in", "out", "return"], weights=[0.35, 0.55, 0.10]
                    )[0]
                    if op_id in existing_ids:
                        continue
                    local_dt = datetime.combine(
                        day, time(hour, minute), tzinfo=local_tz()
                    )
                    db.add(
                        Operation(
                            op_id=op_id,
                            pvz_id=pvz.id,
                            type=op_type,
                            ts=local_dt.astimezone(UTC),
                            quantity=1,
                            comment="Синтетические данные seed",
                            created_by=operator_id,
                        )
                    )
                    created += 1
    db.flush()
    return created


def _ensure_problem_rows(db: Session, pvz: Pvz) -> None:
    existing = db.scalar(select(ProblemRow.id).limit(1))
    if existing is not None:
        return
    samples = [
        (
            "OUT_OF_SCHEDULE",
            "Операция вне рабочих часов",
            {"op_id": "demo-out-1", "pvz_id": pvz.id, "type": "out", "ts": "2026-11-01T23:15:00", "quantity": 1},
        ),
        (
            "UNKNOWN_PVZ",
            "ПВЗ с id=9999 не найден",
            {"op_id": "demo-unknown-1", "pvz_id": 9999, "type": "in", "ts": "2026-11-01T12:00:00", "quantity": 1},
        ),
        (
            "INVALID_TYPE",
            "Недопустимый тип операции: transfer",
            {"op_id": "demo-type-1", "pvz_id": pvz.id, "type": "transfer", "ts": "2026-11-01T12:00:00", "quantity": 1},
        ),
        (
            "NO_SCHEDULE",
            "На дату нет расписания",
            {"op_id": "demo-noschedule-1", "pvz_id": pvz.id, "type": "in", "ts": "2026-11-02T12:00:00", "quantity": 1},
        ),
    ]
    for code, message, payload in samples:
        db.add(
            ProblemRow(
                correlation_id=f"seed-{code.lower()}",
                raw_payload=payload,
                code=code,
                message=message,
                pvz_id=pvz.id if code not in ("UNKNOWN_PVZ", "NO_SCHEDULE") else None,
                status="NEW",
            )
        )


def seed_database() -> dict[str, int]:
    db = SessionLocal()
    try:
        today = date.today()
        period_start = today - timedelta(days=13)
        period_end = today

        pvz_records: list[tuple[Pvz, dict]] = []
        pvz_by_name: dict[str, Pvz] = {}
        for data in PVZ_SEED:
            pvz = _get_or_create_pvz(db, data)
            pvz_by_name[pvz.name] = pvz
            _ensure_schedules(db, pvz, data)
            _ensure_tariffs(db, pvz, period_start)
            _ensure_costs(db, pvz, period_start, period_end)
            pvz_records.append((pvz, data))
        db.flush()

        users = _ensure_users(db, pvz_by_name)
        _ensure_problem_rows(db, pvz_by_name["ПВЗ Москва-1"])
        created_ops = _ensure_operations(db, pvz_records, users, period_start, period_end)
        db.commit()

        summary = {
            "pvz": len(db.scalars(select(Pvz)).all()),
            "schedules": len(db.scalars(select(Schedule)).all()),
            "users": len(db.scalars(select(User)).all()),
            "operations": len(db.scalars(select(Operation)).all()),
            "operations_created_now": created_ops,
            "tariffs": len(db.scalars(select(Tariff)).all()),
            "costs": len(db.scalars(select(Cost)).all()),
            "problem_rows": len(db.scalars(select(ProblemRow)).all()),
            "period": f"{period_start.isoformat()}..{period_end.isoformat()}",
        }
        print("Seed completed:")
        for key, value in summary.items():
            print(f"  {key}: {value}")
        print(f"Demo password for all users: {DEMO_PASSWORD}")
        return summary
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
