from __future__ import annotations


def test_zones_list_and_scope(client, headers, dataset) -> None:
    analyst = client.get("/api/v1/pvz/zones", headers=headers["analyst"])
    assert analyst.status_code == 200
    body = analyst.json()
    assert len(body["items"]) == 3
    assert len(body["incomplete"]) == 1
    assert body["incomplete"][0]["pvz_id"] == dataset["pvz3"].id

    msk = client.get("/api/v1/pvz/zones", headers=headers["supervisor_msk"]).json()
    assert {item["region"] for item in msk["items"]} == {"Москва"}
    spb = client.get("/api/v1/pvz/zones", headers=headers["supervisor_spb"]).json()
    assert not spb["items"]
    assert len(spb["incomplete"]) == 1


def test_zone_analysis_clusters_and_permissions(client, headers, dataset) -> None:
    default_response = client.post(
        "/api/v1/pvz/zones/analyze",
        json={"threshold": 0.3},
        headers=headers["geoanalyst"],
    )
    assert default_response.status_code == 200, default_response.text
    default_body = default_response.json()
    assert default_body["threshold"] == 0.3
    assert default_body["k"] == 3
    assert default_body["clusters"]

    response = client.post(
        "/api/v1/pvz/zones/analyze",
        json={"threshold": 0.3, "k": 2},
        headers=headers["geoanalyst"],
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["zones"]
    assert len(body["pairs"]) >= 3
    assert body["clusters"]
    assert any(item["pvz_id"] == dataset["pvz1"].id for item in body["unprofitable"])
    assert len(body["incomplete"]) == 1
    flagged = next(
        item for item in body["unprofitable"] if item["pvz_id"] == dataset["pvz1"].id
    )
    assert flagged["overlaps_count"] >= 2
    assert flagged["recommendation"]

    forbidden = client.post(
        "/api/v1/pvz/zones/analyze",
        json={"threshold": 0.3, "k": 3},
        headers=headers["analyst"],
    )
    assert forbidden.status_code == 403


def test_zone_export_csv_and_json(client, headers, dataset) -> None:
    csv_response = client.get(
        "/api/v1/pvz/zones/export?format=csv", headers=headers["analyst"]
    )
    assert csv_response.status_code == 200
    lines = [line for line in csv_response.text.splitlines() if line]
    assert lines[0].startswith("pvz_id,name,region")
    assert len(lines) == 5  # 4 ПВЗ + заголовок
    assert any(",0," in line for line in lines[1:])

    json_response = client.get(
        "/api/v1/pvz/zones/export?format=json", headers=headers["analyst"]
    )
    assert json_response.status_code == 200
    body = json_response.json()
    assert len(body["items"]) == 4
    assert any(item["geo_complete"] == "0" for item in body["items"])

    forbidden = client.get(
        "/api/v1/pvz/zones/export?format=json", headers=headers["operator"]
    )
    assert forbidden.status_code == 403


def test_geo_update_validation_and_audit(client, headers, dataset) -> None:
    pvz_id = dataset["pvz3"].id
    response = client.patch(
        f"/api/v1/pvz/zones/{pvz_id}/geo",
        json={"lat": 59.93, "lon": 30.31, "radius_m": 700},
        headers=headers["geoanalyst"],
    )
    assert response.status_code == 200, response.text
    assert response.json()["zone"]["geo_complete"] is True

    zones = client.get("/api/v1/pvz/zones", headers=headers["analyst"]).json()
    assert not zones["incomplete"]

    invalid = client.patch(
        f"/api/v1/pvz/zones/{pvz_id}/geo",
        json={"lat": 999},
        headers=headers["geoanalyst"],
    )
    assert invalid.status_code == 422

    forbidden = client.patch(
        f"/api/v1/pvz/zones/{pvz_id}/geo",
        json={"lat": 59.93},
        headers=headers["analyst"],
    )
    assert forbidden.status_code == 403

    audit = client.get(
        "/api/v1/audit-log?entity=pvz_geo", headers=headers["finance"]
    ).json()
    assert audit["total"] >= 1
