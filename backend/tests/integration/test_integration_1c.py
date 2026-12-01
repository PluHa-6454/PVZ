from __future__ import annotations

import csv
import io

from app.core.config import settings


def test_1c_operations_json_and_csv(client, headers, dataset) -> None:
    params = {
        "date_from": dataset["working_day"].isoformat(),
        "date_to": dataset["working_day"].isoformat(),
        "pvz_id": dataset["pvz1"].id,
    }
    response = client.get(
        "/api/v1/integration/1c/operations", params=params, headers=headers["analyst"]
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["schema_version"] == "1.0"
    assert body["total"] == 3
    assert len({item["op_id"] for item in body["items"]}) == 3
    assert {"op_id", "pvz_id", "type", "ts", "quantity"} <= set(body["items"][0])

    csv_response = client.get(
        "/api/v1/integration/1c/operations",
        params={**params, "format": "csv"},
        headers=headers["analyst"],
    )
    assert csv_response.status_code == 200
    reader = csv.reader(io.StringIO(csv_response.text))
    header = next(reader)
    assert header[0] == "op_id"
    assert len([row for row in reader if row]) == 3


def test_1c_load_json_and_csv(client, headers, dataset) -> None:
    params = {
        "date_from": dataset["working_day"].isoformat(),
        "date_to": dataset["working_day"].isoformat(),
        "pvz_id": dataset["pvz1"].id,
    }
    response = client.get(
        "/api/v1/integration/1c/load", params=params, headers=headers["analyst"]
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 12
    assert body["fields"][:6] == ["pvz_id", "date", "hour", "ops", "capacity", "load"]

    csv_response = client.get(
        "/api/v1/integration/1c/load",
        params={**params, "format": "csv"},
        headers=headers["analyst"],
    )
    assert csv_response.status_code == 200
    lines = [line for line in csv_response.text.splitlines() if line]
    assert lines[0] == "pvz_id,date,hour,ops,capacity,load,overload,status"
    assert len(lines) == 13


def test_integration_api_key(client, headers, dataset, monkeypatch) -> None:
    monkeypatch.setattr(settings, "integration_api_key", "test-key")
    params = {
        "date_from": dataset["working_day"].isoformat(),
        "date_to": dataset["working_day"].isoformat(),
    }
    no_auth = client.get("/api/v1/integration/1c/load", params=params)
    assert no_auth.status_code == 401
    ok = client.get(
        "/api/v1/integration/1c/load",
        params=params,
        headers={"X-Integration-Key": "test-key"},
    )
    assert ok.status_code == 200
    bad = client.get(
        "/api/v1/integration/1c/load",
        params=params,
        headers={"X-Integration-Key": "wrong"},
    )
    assert bad.status_code == 401
