from __future__ import annotations

import time
from datetime import datetime, time as dt_time, UTC

import pytest

from app.core.time_utils import local_tz
from app.models.operation import Operation


def _add_operations(dataset, count: int = 300) -> None:
    db = dataset["db"]
    pvz1 = dataset["pvz1"]
    day = dataset["working_day"]
    for index in range(count):
        hour = 9 + (index % 12)
        minute = index % 60
        ts = datetime.combine(day, dt_time(hour, minute), tzinfo=local_tz()).astimezone(
            UTC
        )
        db.add(
            Operation(
                op_id=f"perf-{index}",
                pvz_id=pvz1.id,
                type="out",
                ts=ts,
                quantity=1,
            )
        )
    db.commit()


@pytest.mark.perf
def test_report_200_plus_operations_under_2s(client, headers, dataset) -> None:
    _add_operations(dataset, 300)
    started = time.perf_counter()
    response = client.get(
        "/api/v1/reports/load",
        params={
            "date_from": dataset["working_day"].isoformat(),
            "date_to": dataset["working_day"].isoformat(),
            "pvz_id": dataset["pvz1"].id,
            "page_size": 1000,
        },
        headers=headers["analyst"],
    )
    elapsed = time.perf_counter() - started
    assert response.status_code == 200
    assert response.json()["totals"]["total_ops"] == 308
    assert elapsed < 2.0, f"report took {elapsed:.3f}s"


@pytest.mark.perf
def test_finance_under_3s(client, headers, dataset) -> None:
    _add_operations(dataset, 300)
    started = time.perf_counter()
    response = client.get(
        "/api/v1/finance/efficiency",
        params={
            "date_from": dataset["working_day"].isoformat(),
            "date_to": dataset["working_day"].isoformat(),
        },
        headers=headers["finance"],
    )
    elapsed = time.perf_counter() - started
    assert response.status_code == 200
    assert elapsed < 3.0, f"finance took {elapsed:.3f}s"


@pytest.mark.perf
def test_zones_analysis_under_5s(client, headers, dataset) -> None:
    started = time.perf_counter()
    response = client.post(
        "/api/v1/pvz/zones/analyze",
        json={"threshold": 0.3, "k": 3},
        headers=headers["geoanalyst"],
    )
    elapsed = time.perf_counter() - started
    assert response.status_code == 200
    assert elapsed < 5.0, f"analysis took {elapsed:.3f}s"
