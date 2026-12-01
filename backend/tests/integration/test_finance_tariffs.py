from __future__ import annotations

from datetime import timedelta


def _finance_params(dataset, **extra):
    params = {
        "date_from": dataset["working_day"].isoformat(),
        "date_to": dataset["working_day"].isoformat(),
        "pvz_id": dataset["pvz1"].id,
    }
    params.update(extra)
    return params


def test_finance_formulas(client, headers, dataset) -> None:
    response = client.get(
        "/api/v1/finance/efficiency",
        params=_finance_params(dataset),
        headers=headers["finance"],
    )
    assert response.status_code == 200, response.text
    item = response.json()["items"][0]
    assert item["revenue"] == 75.0
    assert item["total_ops"] == 8
    assert item["ops_by_type"] == {"in": 1, "out": 2, "return": 5}
    # fixed 1000 за 31 день -> 1/31, variable 1 × 8 операций
    assert abs(item["fixed_costs"] - 1000 / 31) < 0.02
    assert item["variable_costs"] == 8.0
    assert abs(item["costs"] - (item["fixed_costs"] + 8.0)) < 0.02
    assert abs(item["margin"] - (75.0 - item["costs"])) < 0.02
    assert item["unprofitable"] is False
    assert item["status"] == "OK"


def test_tariff_versioning_and_history(client, headers, dataset) -> None:
    pvz_id = dataset["pvz1"].id
    existing = client.get(
        f"/api/v1/pvz/{pvz_id}/tariffs", headers=headers["finance"]
    ).json()["items"]
    assert len(existing) == 1
    payload = {
        "valid_from": (dataset["working_day"] + timedelta(days=40)).isoformat(),
        "tariff_in": 11,
        "tariff_out": 21,
        "tariff_return": 6,
    }
    created = client.post(
        f"/api/v1/pvz/{pvz_id}/tariffs", json=payload, headers=headers["finance"]
    )
    assert created.status_code == 201, created.text
    new_id = created.json()["id"]
    tariffs = client.get(
        f"/api/v1/pvz/{pvz_id}/tariffs", headers=headers["finance"]
    ).json()["items"]
    assert len(tariffs) == 2
    old = next(item for item in tariffs if item["id"] != new_id)
    assert old["valid_to"] is not None

    history = client.get(
        f"/api/v1/tariffs/{new_id}/history", headers=headers["finance"]
    )
    assert history.status_code == 200
    assert any(item["action"] == "create" for item in history.json()["items"])
    old_history = client.get(
        f"/api/v1/tariffs/{old['id']}/history", headers=headers["finance"]
    ).json()
    assert any(item["action"] == "update" for item in old_history["items"])


def test_negative_tariff_rejected(client, headers, dataset) -> None:
    response = client.post(
        f"/api/v1/pvz/{dataset['pvz1'].id}/tariffs",
        json={
            "valid_from": dataset["working_day"].isoformat(),
            "tariff_in": -1,
            "tariff_out": 1,
            "tariff_return": 1,
        },
        headers=headers["finance"],
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_cost_crud_and_audit(client, headers, dataset) -> None:
    pvz_id = dataset["pvz1"].id
    created = client.post(
        "/api/v1/costs",
        json={
            "pvz_id": pvz_id,
            "name": "Электроэнергия",
            "kind": "fixed",
            "amount": 500,
            "period_from": dataset["working_day"].isoformat(),
            "period_to": (dataset["working_day"] + timedelta(days=10)).isoformat(),
        },
        headers=headers["finance"],
    )
    assert created.status_code == 201, created.text
    cost_id = created.json()["id"]
    updated = client.patch(
        f"/api/v1/costs/{cost_id}",
        json={"amount": 700},
        headers=headers["finance"],
    )
    assert updated.status_code == 200
    assert updated.json()["amount"] == 700

    audit = client.get(
        "/api/v1/audit-log?entity=cost", headers=headers["finance"]
    )
    assert audit.status_code == 200
    assert any(item["action"] == "update" for item in audit.json()["items"])

    deleted = client.delete(f"/api/v1/costs/{cost_id}", headers=headers["finance"])
    assert deleted.status_code == 204


def test_pvz_admin_sees_only_own_audit(client, headers, dataset) -> None:
    audit = client.get("/api/v1/audit-log", headers=headers["pvz_admin"])
    assert audit.status_code == 200
    assert all(
        item["pvz_id"] == dataset["pvz1"].id for item in audit.json()["items"]
    )
