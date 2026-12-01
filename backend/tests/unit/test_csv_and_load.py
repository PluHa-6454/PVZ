from __future__ import annotations

from datetime import date, time

from app.models.schedule import Schedule
from app.services.csv_exporter import (
    LOAD_CSV_HEADERS,
    load_rows_to_csv,
    validate_load_csv,
)
from app.services.load_calculator import LoadRow, schedule_hours


def _row(hour: int, ops: int, capacity: float = 10) -> LoadRow:
    return LoadRow(
        pvz_id=1,
        date=date(2026, 11, 30),
        hour=hour,
        ops=ops,
        capacity=capacity,
        load=round(ops / capacity, 4),
        overload=ops / capacity > 1.0,
    )


def test_csv_header_and_validation() -> None:
    rows = [_row(9, 2), _row(10, 0), _row(11, 11)]
    text = load_rows_to_csv(rows)
    lines = text.strip().splitlines()
    assert lines[0].split(",") == LOAD_CSV_HEADERS
    assert len(lines) == 4
    valid, checked, expected = validate_load_csv(text, rows)
    assert valid is True
    assert checked == expected == 3


def test_empty_csv_contains_header_only() -> None:
    text = load_rows_to_csv([])
    assert text.strip() == ",".join(LOAD_CSV_HEADERS)


def test_csv_invalid_file() -> None:
    valid, checked, expected = validate_load_csv("wrong,header\n", [])
    assert valid is False
    assert checked == 0


def test_schedule_hours_whole_and_partial() -> None:
    whole = Schedule(
        pvz_id=1, weekday=0, open_time=time(9, 0), close_time=time(21, 0)
    )
    partial = Schedule(
        pvz_id=1, weekday=0, open_time=time(9, 0), close_time=time(21, 30)
    )
    assert schedule_hours(whole)[0] == 9
    assert schedule_hours(whole)[-1] == 20
    assert schedule_hours(partial)[-1] == 21
    assert len(schedule_hours(whole)) == 12
