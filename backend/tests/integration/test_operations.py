from __future__ import annotations


def _payload(dataset, op_id: str, *, pvz_id: int | None = None, op_type: str = "in", at: str | None = None, quantity: int = 1):
    day = dataset["working_day"].isoformat()
    return {
        "op_id": op_id,
        "pvz_id": pvz_id or dataset["pvz1"].id,
        "type": op_type,
        "ts": at or f"{day}T12:00:00",
        "quantity": quantity,
    }


def test_create_operation_and_idempotency(client, headers, dataset) -> None:
    payload = _payload(dataset, "uc1-1", op_type="out", at=f"{dataset['working_day'].isoformat()}T12:30:00")
    response = client.post("/api/v1/operations", json=payload, headers=headers["operator"])
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["duplicate"] is False
    assert body["operation"]["op_id"] == "uc1-1"
    assert body["correlation_id"]

    duplicate = client.post("/api/v1/operations", json=payload, headers=headers["operator"])
    assert duplicate.status_code == 200
    assert duplicate.json()["duplicate"] is True

    journal = client.get(
        f"/api/v1/operations?pvz_id={dataset['pvz1'].id}",
        headers=headers["operator"],
    )
    assert journal.status_code == 200
    assert sum(1 for item in journal.json()["items"] if item["op_id"] == "uc1-1") == 1


def test_invalid_type_goes_to_problem_rows(client, headers, dataset) -> None:
    payload = _payload(dataset, "uc1-invalid-type", op_type="transfer")
    response = client.post("/api/v1/operations", json=payload, headers=headers["operator"])
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_TYPE"

    rows = client.get(
        "/api/v1/problem-rows?code=INVALID_TYPE", headers=headers["analyst"]
    ).json()
    assert rows["total"] >= 1
    assert rows["items"][0]["raw_payload"]["op_id"] == "uc1-invalid-type"


def test_unknown_pvz(client, headers, dataset) -> None:
    payload = _payload(dataset, "uc1-unknown", pvz_id=9999)
    response = client.post("/api/v1/operations", json=payload, headers=headers["analyst"])
    assert response.status_code == 403  # аналитик не регистрирует операции
    response = client.post(
        "/api/v1/operations",
        json={**payload, "pvz_id": 9999},
        headers=headers["pvz_admin"],
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNKNOWN_PVZ"


def test_out_of_schedule(client, headers, dataset) -> None:
    payload = _payload(
        dataset,
        "uc1-late",
        at=f"{dataset['working_day'].isoformat()}T22:30:00",
    )
    response = client.post("/api/v1/operations", json=payload, headers=headers["operator"])
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "OUT_OF_SCHEDULE"


def test_no_schedule_day(client, headers, dataset) -> None:
    payload = _payload(
        dataset,
        "uc1-sunday",
        at=f"{dataset['closed_day'].isoformat()}T12:00:00",
    )
    response = client.post("/api/v1/operations", json=payload, headers=headers["operator"])
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "NO_SCHEDULE"

    rows = client.get(
        "/api/v1/problem-rows?code=NO_SCHEDULE", headers=headers["analyst"]
    ).json()
    assert rows["total"] >= 1


def test_problem_row_status_update(client, headers, dataset) -> None:
    payload = _payload(dataset, "uc1-status", op_type="bad")
    client.post("/api/v1/operations", json=payload, headers=headers["operator"])
    rows = client.get(
        "/api/v1/problem-rows?code=INVALID_TYPE", headers=headers["analyst"]
    ).json()
    row_id = rows["items"][0]["id"]
    updated = client.patch(
        f"/api/v1/problem-rows/{row_id}",
        json={"status": "PROCESSED"},
        headers=headers["analyst"],
    )
    assert updated.status_code == 200
    assert updated.json()["row"]["status"] == "PROCESSED"
