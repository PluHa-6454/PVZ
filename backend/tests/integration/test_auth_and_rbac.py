from __future__ import annotations


def test_login_and_me(client, login) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"username": "analyst", "password": "secret"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "analyst"
    assert body["access_token"]

    me = client.get("/api/v1/auth/me", headers=login("analyst"))
    assert me.status_code == 200
    assert me.json()["username"] == "analyst"


def test_login_wrong_password_and_no_token(client) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"username": "analyst", "password": "wrong"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert client.get("/api/v1/auth/me").status_code == 401


def test_logout_revokes_token(client, headers) -> None:
    token_headers = headers["analyst"]
    response = client.post("/api/v1/auth/logout", headers=token_headers)
    assert response.status_code == 204
    after = client.get("/api/v1/auth/me", headers=token_headers)
    assert after.status_code == 401


def test_role_restrictions(client, headers, dataset) -> None:
    pvz1 = dataset["pvz1"]
    pvz2 = dataset["pvz2"]
    payload = {
        "op_id": "rbac-1",
        "pvz_id": pvz2.id,
        "type": "in",
        "ts": f"{dataset['working_day'].isoformat()}T10:00:00",
        "quantity": 1,
    }
    assert client.post("/api/v1/operations", json=payload, headers=headers["operator"]).status_code == 403

    payload["op_id"] = "rbac-2"
    payload["pvz_id"] = pvz1.id
    assert client.post("/api/v1/operations", json=payload, headers=headers["operator"]).status_code == 201

    assert (
        client.get(
            "/api/v1/reports/load",
            params={"pvz_id": pvz2.id},
            headers=headers["operator"],
        ).status_code
        == 403
    )

    # Геоаналитик не имеет доступа к отчётам, аналитик — к тарифам.
    assert (
        client.get("/api/v1/reports/load", headers=headers["geoanalyst"]).status_code == 403
    )
    tariff_body = {
        "valid_from": dataset["working_day"].isoformat(),
        "tariff_in": 1,
        "tariff_out": 2,
        "tariff_return": 1,
    }
    assert (
        client.post(
            f"/api/v1/pvz/{pvz1.id}/tariffs",
            json=tariff_body,
            headers=headers["analyst"],
        ).status_code
        == 403
    )

    assert (
        client.get("/api/v1/audit-log", headers=headers["analyst"]).status_code == 403
    )
