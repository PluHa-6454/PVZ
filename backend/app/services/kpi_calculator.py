from __future__ import annotations

from app.core.config import settings
from app.services.csv_exporter import validate_load_csv
from app.services.load_calculator import LoadRow

PEAK_TARGET_MIN = 70.0
PEAK_TARGET_MAX = 90.0
OVERLOAD_TARGET_MAX = 10.0
LOW_LOAD_TARGET_MAX = 20.0


def calculate_kpi(
    rows: list[LoadRow],
    *,
    peak_hours: list[int],
    low_load_threshold: float | None = None,
) -> list[dict[str, object]]:
    low_threshold = (
        settings.low_load_threshold if low_load_threshold is None else low_load_threshold
    )
    working = [row for row in rows if row.load is not None and row.hour is not None]
    peak = [row for row in working if row.hour in peak_hours]

    overload_share = (
        sum(1 for row in working if row.overload) / len(working) * 100 if working else None
    )
    avg_peak_load = (
        sum(row.load for row in peak) / len(peak) * 100 if peak else None  # type: ignore[operator]
    )
    low_share = (
        sum(1 for row in working if (row.load or 0) < low_threshold) / len(working) * 100
        if working
        else None
    )

    # Точность расчёта: пересчитываем load по каждой строке.
    accuracy_checked = 0
    accuracy_valid = 0
    for row in working:
        accuracy_checked += 1
        if row.capacity and row.capacity > 0 and row.load is not None:
            if abs(row.load - row.ops / row.capacity) <= 0.001:
                accuracy_valid += 1
    accuracy = (accuracy_valid / accuracy_checked * 100) if accuracy_checked else 100.0

    # Правильность отчёта/CSV: сравниваем сгенерированный CSV со строками отчёта.
    from app.services.csv_exporter import load_rows_to_csv

    csv_ok, _, _ = validate_load_csv(load_rows_to_csv(rows), rows)
    csv_correctness = 100.0 if csv_ok else 0.0

    return [
        {
            "name": "overload_share",
            "value": round(overload_share, 2) if overload_share is not None else None,
            "unit": "%",
            "target": "не более 10%",
            "compliant": overload_share is not None and overload_share <= OVERLOAD_TARGET_MAX,
            "description": "Доля рабочих часов с перегрузкой load > 1,0",
        },
        {
            "name": "avg_peak_load",
            "value": round(avg_peak_load, 2) if avg_peak_load is not None else None,
            "unit": "%",
            "target": "70–90%",
            "compliant": (
                avg_peak_load is not None
                and PEAK_TARGET_MIN <= avg_peak_load <= PEAK_TARGET_MAX
            ),
            "description": "Средняя загрузка в часы пик",
        },
        {
            "name": "low_load_share",
            "value": round(low_share, 2) if low_share is not None else None,
            "unit": "%",
            "target": "не более 20%",
            "compliant": low_share is not None and low_share <= LOW_LOAD_TARGET_MAX,
            "description": "Доля рабочих часов с загрузкой ниже 30%",
        },
        {
            "name": "calculation_accuracy",
            "value": round(accuracy, 2),
            "unit": "%",
            "target": "100% на тестовых данных",
            "compliant": accuracy == 100.0,
            "description": "Часы, где load совпадает с ops / capacity",
        },
        {
            "name": "report_csv_correctness",
            "value": csv_correctness,
            "unit": "%",
            "target": "100% проверенных строк",
            "compliant": csv_correctness == 100.0,
            "description": "Строки CSV содержат шесть полей и совпадают с отчётом",
        },
    ]


def kpi_by_pvz(
    rows: list[LoadRow],
    pvz_names: dict[int, str],
    peak_hours: list[int],
) -> list[dict[str, object]]:
    grouped: dict[int, list[LoadRow]] = {}
    for row in rows:
        grouped.setdefault(row.pvz_id, []).append(row)
    result: list[dict[str, object]] = []
    for pvz_id, pvz_rows in sorted(grouped.items()):
        metrics = calculate_kpi(pvz_rows, peak_hours=peak_hours)
        by_name = {metric["name"]: metric for metric in metrics}
        result.append(
            {
                "pvz_id": pvz_id,
                "pvz_name": pvz_names.get(pvz_id, str(pvz_id)),
                "overload_share": by_name["overload_share"]["value"],
                "avg_peak_load": by_name["avg_peak_load"]["value"],
                "low_load_share": by_name["low_load_share"]["value"],
                "working_hours": sum(1 for row in pvz_rows if row.load is not None),
            }
        )
    return result
