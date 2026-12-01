from __future__ import annotations

import csv
import io


def _params(dataset, **extra):
    params = {
        "date_from": dataset["working_day"].isoformat(),
        "date_to": dataset["working_day"].isoformat(),
    }
    params.update(extra)
    return params


def test_load_report_empty_hours_and_totals(client, headers, dataset) -> None:
    response = client.get(
        "/api/v1/reports/load",
        params=_params(dataset, pvz_id=dataset["pvz1"].id),
        headers=headers["analyst"],
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 12
    assert body["totals"]["total_ops"] == 8
    by_hour = {item["hour"]: item for item in body["items"]}
    assert by_hour[9]["ops"] == 2
    assert by_hour[9]["load"] == 0.2
    assert by_hour[10]["ops"] == 1
    assert by_hour[11]["ops"] == 0
    assert by_hour[11]["load"] == 0.0
    assert by_hour[18]["ops"] == 5
    assert by_hour[18]["load"] == 0.5
    assert all(not item["overload"] for item in body["items"])
    assert body["messages"] == []


def test_report_filters_region_type_and_heatmap(client, headers, dataset) -> None:
    region = client.get(
        "/api/v1/reports/load",
        params=_params(dataset, region="Москва"),
        headers=headers["analyst"],
    ).json()
    assert region["total"] > 0
    assert {item["region"] for item in region["items"]} == {"Москва"}

    typed = client.get(
        "/api/v1/reports/load",
        params=_params(dataset, pvz_id=dataset["pvz1"].id, op_type="out"),
        headers=headers["analyst"],
    ).json()
    assert typed["totals"]["total_ops"] == 2

    heatmap = client.get(
        "/api/v1/reports/load/heatmap",
        params=_params(dataset, pvz_id=dataset["pvz1"].id),
        headers=headers["analyst"],
    ).json()
    assert heatmap["hours"] == list(range(9, 21))
    assert len(heatmap["cells"]) == 12


def test_no_schedule_message(client, headers, dataset) -> None:
    response = client.get(
        "/api/v1/reports/load",
        params={
            "date_from": dataset["working_day"].isoformat(),
            "date_to": dataset["closed_day"].isoformat(),
            "pvz_id": dataset["pvz1"].id,
        },
        headers=headers["analyst"],
    )
    body = response.json()
    assert response.status_code == 200
    assert any(message["code"] == "NO_SCHEDULE" for message in body["messages"])


def test_region_summary(client, headers, dataset) -> None:
    response = client.get(
        "/api/v1/reports/region/summary",
        params={
            "date_from": dataset["working_day"].isoformat(),
            "date_to": dataset["working_day"].isoformat(),
            "region": "Москва",
        },
        headers=headers["supervisor_msk"],
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["items"]) == 3
    assert all(item["region"] == "Москва" for item in body["items"])
    assert [item["rank"] for item in body["items"]] == [1, 2, 3]
    forbidden = client.get(
        "/api/v1/reports/region/summary",
        params={
            "date_from": dataset["working_day"].isoformat(),
            "date_to": dataset["working_day"].isoformat(),
            "region": "Санкт-Петербург",
        },
        headers=headers["supervisor_msk"],
    )
    assert forbidden.status_code == 403


def test_csv_matches_report(client, headers, dataset) -> None:
    report = client.get(
        "/api/v1/reports/load",
        params=_params(dataset, pvz_id=dataset["pvz1"].id),
        headers=headers["analyst"],
    ).json()
    response = client.get(
        "/api/v1/reports/load/export",
        params=_params(dataset, pvz_id=dataset["pvz1"].id),
        headers=headers["analyst"],
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    reader = csv.reader(io.StringIO(response.text))
    header = next(reader)
    assert header == ["pvz_id", "date", "hour", "ops", "capacity", "load"]
    rows = [row for row in reader if row]
    assert len(rows) == len(report["items"]) == 12
    for csv_row, item in zip(rows, report["items"], strict=True):
        assert int(csv_row[0]) == item["pvz_id"]
        assert csv_row[1] == item["date"]
        assert int(csv_row[2]) == item["hour"]
        assert int(csv_row[3]) == item["ops"]
        assert abs(float(csv_row[4]) - item["capacity"]) < 1e-9
        assert abs(float(csv_row[5]) - item["load"]) < 1e-4


def test_kpi_five_metrics_and_compare(client, headers, dataset) -> None:
    response = client.get(
        "/api/v1/kpi",
        params=_params(dataset, pvz_id=dataset["pvz1"].id),
        headers=headers["analyst"],
    )
    assert response.status_code == 200, response.text
    body = response.json()
    names = [metric["name"] for metric in body["metrics"]]
    assert names == [
        "overload_share",
        "avg_peak_load",
        "low_load_share",
        "calculation_accuracy",
        "report_csv_correctness",
    ]
    assert body["metrics"][3]["value"] == 100.0
    assert body["metrics"][4]["value"] == 100.0
    assert body["working_hours"] == 12
    assert len(body["by_pvz"]) == 1

    compare = client.get(
        "/api/v1/kpi/compare",
        params={
            "period1_from": dataset["working_day"].isoformat(),
            "period1_to": dataset["working_day"].isoformat(),
            "period2_from": dataset["closed_day"].isoformat(),
            "period2_to": dataset["closed_day"].isoformat(),
            "pvz_id": dataset["pvz1"].id,
        },
        headers=headers["analyst"],
    )
    assert compare.status_code == 200
    assert len(compare.json()["delta"]) == 5


def test_empty_report_is_safe(client, headers, dataset) -> None:
    response = client.get(
        "/api/v1/reports/load",
        params={
            "date_from": "2020-01-01",
            "date_to": "2020-01-02",
            "pvz_id": dataset["pvz1"].id,
        },
        headers=headers["analyst"],
    )
    assert response.status_code == 200
    assert response.json()["totals"]["total_ops"] == 0


def test_no_capacity_is_explicit(client, headers, dataset) -> None:
    dataset["pvz1"].capacity_per_hour = None
    dataset["db"].commit()
    response = client.get(
        "/api/v1/reports/load",
        params=_params(dataset, pvz_id=dataset["pvz1"].id),
        headers=headers["analyst"],
    )
    assert response.status_code == 200
    body = response.json()
    assert any(message["code"] == "NO_CAPACITY" for message in body["messages"])
    assert body["totals"]["working_hours"] == 0
    assert all(item["load"] is None for item in body["items"])
    assert {item["status"] for item in body["items"]} == {"NO_CAPACITY"}
