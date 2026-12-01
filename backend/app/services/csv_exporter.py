from __future__ import annotations

import csv
import io

from app.core.config import settings
from app.services.load_calculator import LoadRow

LOAD_CSV_HEADERS = ["pvz_id", "date", "hour", "ops", "capacity", "load"]
LOAD_1C_HEADERS = LOAD_CSV_HEADERS + ["overload", "status"]
OPERATIONS_1C_HEADERS = [
    "op_id",
    "pvz_id",
    "pvz_name",
    "region",
    "type",
    "ts",
    "quantity",
    "comment",
]


def _format_float(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.4f}".rstrip("0").rstrip(".")


def load_rows_to_csv(rows: list[LoadRow], include_status: bool = False) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=settings.csv_delimiter, lineterminator="\n")
    writer.writerow(LOAD_1C_HEADERS if include_status else LOAD_CSV_HEADERS)
    for row in rows:
        if row.hour is None:
            continue
        base = [
            row.pvz_id,
            row.date.isoformat(),
            row.hour,
            row.ops,
            _format_float(row.capacity),
            _format_float(row.load),
        ]
        if include_status:
            base.extend(["1" if row.overload else "0", row.status])
        writer.writerow(base)
    return buffer.getvalue()


def rows_to_csv(headers: list[str], rows: list[list[object]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=settings.csv_delimiter, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if value is None else value for value in row])
    return buffer.getvalue()


def validate_load_csv(csv_text: str, rows: list[LoadRow]) -> tuple[bool, int, int]:
    """Самопроверка CSV: заголовки, шесть полей, число строк, load = ops/capacity."""
    expected = [row for row in rows if row.hour is not None]
    try:
        reader = csv.reader(io.StringIO(csv_text), delimiter=settings.csv_delimiter)
        header = next(reader, None)
        if header != LOAD_CSV_HEADERS:
            return False, 0, len(expected)
        checked = 0
        valid = 0
        for line in reader:
            if not line:
                continue
            checked += 1
            if len(line) != 6:
                continue
            try:
                ops = int(line[3])
                capacity = float(line[4]) if line[4] else None
                load = float(line[5]) if line[5] else None
            except ValueError:
                continue
            if capacity is None:
                if load is None:
                    valid += 1
            elif load is not None and abs(load - ops / capacity) <= 0.001:
                valid += 1
        return valid == checked == len(expected), valid, len(expected)
    except Exception:
        return False, 0, len(expected)
