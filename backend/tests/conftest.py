from __future__ import annotations

import os
import time
from datetime import date, datetime, time as dt_time, timedelta, UTC

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("BCRYPT_ROUNDS", "4")
os.environ.setdefault("AUTO_CREATE_TABLES", "false")
os.environ.setdefault("TIMEZONE", "Europe/Moscow")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.core.time_utils import local_tz
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.cost import Cost
from app.models.operation import Operation
from app.models.pvz import Pvz
from app.models.schedule import Schedule
from app.models.tariff import Tariff
from app.models.user import User

TEST_PASSWORD = "secret"

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)


@event.listens_for(engine, "connect")
def _enable_foreign_keys(dbapi_connection, _connection_record):  # noqa: ANN001
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def local_dt(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, dt_time(hour, minute), tzinfo=local_tz()).astimezone(
        UTC
    )


def _working_day() -> date:
    today = date.today()
    return today + timedelta(days=(0 - today.weekday()) % 7)


@pytest.fixture
def dataset():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    working_day = _working_day()
    closed_day = working_day + timedelta(days=6)
    try:
        pvz1 = Pvz(
            name="Тест Москва-1",
            region="Москва",
            address="Москва, ул. Тестовая, 1",
            capacity_per_hour=10,
            lat=55.7500,
            lon=37.6100,
            radius_m=1000,
        )
        pvz2 = Pvz(
            name="Тест Москва-2",
            region="Москва",
            address="Москва, ул. Тестовая, 2",
            capacity_per_hour=5,
            lat=55.7504,
            lon=37.6105,
            radius_m=800,
        )
        pvz3 = Pvz(
            name="Тест Петербург-1",
            region="Санкт-Петербург",
            address="СПб, Невский, 1",
            capacity_per_hour=20,
            lat=None,
            lon=None,
            radius_m=None,
        )
        pvz4 = Pvz(
            name="Тест Москва-3",
            region="Москва",
            address="Москва, ул. Тестовая, 3",
            capacity_per_hour=8,
            lat=55.7502,
            lon=37.6102,
            radius_m=900,
        )
        db.add_all([pvz1, pvz2, pvz3, pvz4])
        db.flush()

        for weekday in range(6):  # ПВЗ-1 закрыт в воскресенье
            db.add(
                Schedule(
                    pvz_id=pvz1.id,
                    weekday=weekday,
                    open_time=dt_time(9, 0),
                    close_time=dt_time(21, 0),
                )
            )
        for pvz in (pvz2, pvz3, pvz4):
            for weekday in range(7):
                db.add(
                    Schedule(
                        pvz_id=pvz.id,
                        weekday=weekday,
                        open_time=dt_time(9, 0),
                        close_time=dt_time(21, 0),
                    )
                )

        users = {
            "operator1": ("operator", pvz1.id, "Москва"),
            "pvz_admin1": ("pvz_admin", pvz1.id, "Москва"),
            "supervisor_msk": ("supervisor", None, "Москва"),
            "supervisor_spb": ("supervisor", None, "Санкт-Петербург"),
            "analyst": ("analyst", None, None),
            "finance": ("finance", None, None),
            "geoanalyst": ("geoanalyst", None, None),
        }
        password_hash = hash_password(TEST_PASSWORD)
        for username, (role, pvz_id, region) in users.items():
            db.add(
                User(
                    username=username,
                    password_hash=password_hash,
                    role=role,
                    pvz_id=pvz_id,
                    region=region,
                    is_active=True,
                )
            )

        for pvz in (pvz1, pvz2, pvz3, pvz4):
            db.add(
                Tariff(
                    pvz_id=pvz.id,
                    valid_from=working_day - timedelta(days=60),
                    valid_to=None,
                    tariff_in=10,
                    tariff_out=20,
                    tariff_return=5,
                )
            )
            db.add(
                Cost(
                    pvz_id=pvz.id,
                    name="Аренда",
                    kind="fixed",
                    amount=1000,
                    period_from=working_day - timedelta(days=15),
                    period_to=working_day + timedelta(days=15),
                )
            )
            db.add(
                Cost(
                    pvz_id=pvz.id,
                    name="Переменные",
                    kind="variable",
                    amount=1,
                    period_from=working_day - timedelta(days=15),
                    period_to=working_day + timedelta(days=15),
                )
            )

        operations = [
            ("base-1", pvz1.id, "out", local_dt(working_day, 9), 2),
            ("base-2", pvz1.id, "in", local_dt(working_day, 10), 1),
            ("base-3", pvz1.id, "return", local_dt(working_day, 18), 5),
            ("base-4", pvz2.id, "out", local_dt(working_day, 9), 3),
        ]
        for op_id, pvz_id, op_type, ts, quantity in operations:
            db.add(
                Operation(
                    op_id=op_id,
                    pvz_id=pvz_id,
                    type=op_type,
                    ts=ts,
                    quantity=quantity,
                    created_by=None,
                )
            )
        db.commit()

        yield {
            "db": db,
            "pvz1": pvz1,
            "pvz2": pvz2,
            "pvz3": pvz3,
            "pvz4": pvz4,
            "working_day": working_day,
            "closed_day": closed_day,
        }
    finally:
        db.close()


@pytest.fixture
def client(dataset):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def login(client):
    def _login(username: str) -> dict[str, str]:
        response = client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": TEST_PASSWORD},
        )
        assert response.status_code == 200, response.text
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _login


@pytest.fixture
def headers(login):
    return {
        "operator": login("operator1"),
        "pvz_admin": login("pvz_admin1"),
        "supervisor_msk": login("supervisor_msk"),
        "supervisor_spb": login("supervisor_spb"),
        "analyst": login("analyst"),
        "finance": login("finance"),
        "geoanalyst": login("geoanalyst"),
    }


@pytest.fixture
def timer():
    class Timer:
        def __enter__(self):
            self.started = time.perf_counter()
            return self

        def __exit__(self, *args):
            self.elapsed = time.perf_counter() - self.started

    return Timer()
