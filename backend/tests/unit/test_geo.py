from __future__ import annotations

import math

from app.services.geo_analyzer import (
    GeoZone,
    analyze_zones,
    circle_intersection_area,
    haversine_m,
    overlap_share,
)


def _zone(pvz_id: int, lat: float | None, lon: float | None, radius: float | None) -> GeoZone:
    return GeoZone(
        pvz_id=pvz_id,
        name=f"PVZ-{pvz_id}",
        region="Москва",
        address="",
        lat=lat,
        lon=lon,
        radius_m=radius,
        geo_complete=lat is not None and lon is not None and radius is not None and radius > 0,
        missing_fields=[] if lat and lon and radius else ["geo"],
    )


def test_haversine_one_degree_latitude() -> None:
    distance = haversine_m(55.0, 37.0, 56.0, 37.0)
    assert 110_000 < distance < 112_000


def test_circle_intersection_identical_and_far() -> None:
    assert math.isclose(
        circle_intersection_area(1000, 1000, 0), math.pi * 1000 * 1000, rel_tol=1e-6
    )
    assert circle_intersection_area(1000, 1000, 2500) == 0


def test_overlap_share_uses_smaller_zone() -> None:
    assert overlap_share(1000, 500, 0) == 1.0
    share = overlap_share(1000, 1000, 1000)
    assert 0 < share < 1


def test_analyze_clusters_and_incomplete() -> None:
    zones = [
        _zone(1, 55.7500, 37.6100, 1000),
        _zone(2, 55.7504, 37.6105, 800),
        _zone(3, 55.7502, 37.6102, 900),
        _zone(4, None, None, None),
        _zone(5, 59.93, 30.31, 1000),
    ]
    result = analyze_zones(zones, threshold=0.3, k=2)
    assert len(result.incomplete) == 1
    assert len(result.zones) == 4
    assert any(pair.above_threshold for pair in result.pairs)
    assert result.clusters
    flagged = {int(item["pvz_id"]) for item in result.unprofitable}
    assert 1 in flagged
    assert all(zone.geo_complete for zone in result.zones)
    default_result = analyze_zones(zones, threshold=0.3, k=3)
    assert default_result.clusters
    assert not default_result.unprofitable


def test_analyze_no_intersections_message() -> None:
    zones = [_zone(1, 55.75, 37.61, 500), _zone(2, 59.93, 30.31, 500)]
    result = analyze_zones(zones, threshold=0.3, k=3)
    assert not result.pairs
    assert any("не обнаружено" in message for message in result.messages)
