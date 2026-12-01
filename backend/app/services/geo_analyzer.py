from __future__ import annotations

import math
from dataclasses import dataclass, field

from app.models.pvz import Pvz

EARTH_RADIUS_M = 6_371_008.8


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def circle_area(radius_m: float) -> float:
    return math.pi * radius_m * radius_m


def circle_intersection_area(r1: float, r2: float, distance: float) -> float:
    """Площадь пересечения двух окружностей на плоскости."""
    if r1 <= 0 or r2 <= 0:
        return 0.0
    if distance >= r1 + r2:
        return 0.0
    if distance <= abs(r1 - r2):
        return circle_area(min(r1, r2))

    part1 = r1 * r1 * math.acos(
        max(-1.0, min(1.0, (distance * distance + r1 * r1 - r2 * r2) / (2 * distance * r1)))
    )
    part2 = r2 * r2 * math.acos(
        max(-1.0, min(1.0, (distance * distance + r2 * r2 - r1 * r1) / (2 * distance * r2)))
    )
    part3 = 0.5 * math.sqrt(
        max(
            0.0,
            (-distance + r1 + r2)
            * (distance + r1 - r2)
            * (distance - r1 + r2)
            * (distance + r1 + r2),
        )
    )
    return max(0.0, part1 + part2 - part3)


def overlap_share(r1: float, r2: float, distance: float) -> float:
    smaller = min(r1, r2)
    if smaller <= 0:
        return 0.0
    return circle_intersection_area(r1, r2, distance) / circle_area(smaller)


@dataclass
class GeoZone:
    pvz_id: int
    name: str
    region: str
    address: str
    lat: float | None
    lon: float | None
    radius_m: float | None
    geo_complete: bool
    missing_fields: list[str] = field(default_factory=list)


@dataclass
class GeoPair:
    pvz_a: int
    pvz_a_name: str
    pvz_b: int
    pvz_b_name: str
    distance_m: float
    overlap_area_m2: float
    overlap_share: float
    above_threshold: bool


@dataclass
class GeoCluster:
    cluster_id: int
    pvz_ids: list[int]
    size: int
    overlap_count: int
    unprofitable: bool
    recommendation: str


@dataclass
class GeoAnalysis:
    zones: list[GeoZone]
    pairs: list[GeoPair]
    clusters: list[GeoCluster]
    unprofitable: list[dict[str, object]]
    incomplete: list[GeoZone]
    messages: list[str]


def zone_from_pvz(pvz: Pvz) -> GeoZone:
    return GeoZone(
        pvz_id=pvz.id,
        name=pvz.name,
        region=pvz.region,
        address=pvz.address,
        lat=pvz.lat,
        lon=pvz.lon,
        radius_m=pvz.radius_m,
        geo_complete=pvz.geo_complete(),
        missing_fields=pvz.missing_geo_fields(),
    )


class _UnionFind:
    def __init__(self, items: list[int]) -> None:
        self.parent = {item: item for item in items}

    def find(self, item: int) -> int:
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, a: int, b: int) -> None:
        root_a = self.find(a)
        root_b = self.find(b)
        if root_a != root_b:
            self.parent[root_b] = root_a

    def groups(self) -> dict[int, list[int]]:
        result: dict[int, list[int]] = {}
        for item in self.parent:
            result.setdefault(self.find(item), []).append(item)
        return result


def analyze_zones(
    zones: list[GeoZone],
    *,
    threshold: float = 0.3,
    k: int = 3,
) -> GeoAnalysis:
    complete = [zone for zone in zones if zone.geo_complete]
    incomplete = [zone for zone in zones if not zone.geo_complete]
    pairs: list[GeoPair] = []

    # Предфильтр по bounding box, затем точный haversine.
    for index, first in enumerate(complete):
        assert first.lat is not None and first.lon is not None and first.radius_m is not None
        for second in complete[index + 1 :]:
            assert second.lat is not None and second.lon is not None and second.radius_m is not None
            max_radius = first.radius_m + second.radius_m
            # 1 градус широты ≈ 111_320 м; грубая отсечка далёких пар.
            if abs(first.lat - second.lat) * 111_320 > max_radius:
                continue
            lon_scale = 111_320 * max(0.01, abs(math.cos(math.radians(first.lat))))
            if abs(first.lon - second.lon) * lon_scale > max_radius:
                continue
            distance = haversine_m(first.lat, first.lon, second.lat, second.lon)
            share = overlap_share(first.radius_m, second.radius_m, distance)
            if share <= 0:
                continue
            pairs.append(
                GeoPair(
                    pvz_a=first.pvz_id,
                    pvz_a_name=first.name,
                    pvz_b=second.pvz_id,
                    pvz_b_name=second.name,
                    distance_m=round(distance, 2),
                    overlap_area_m2=round(
                        circle_intersection_area(first.radius_m, second.radius_m, distance), 2
                    ),
                    overlap_share=round(share, 4),
                    above_threshold=share >= threshold,
                )
            )

    significant = [pair for pair in pairs if pair.above_threshold]
    neighbor_count: dict[int, int] = {zone.pvz_id: 0 for zone in complete}
    union_find = _UnionFind([zone.pvz_id for zone in complete])
    for pair in significant:
        neighbor_count[pair.pvz_a] += 1
        neighbor_count[pair.pvz_b] += 1
        union_find.union(pair.pvz_a, pair.pvz_b)

    pvz_by_id = {zone.pvz_id: zone for zone in complete}
    clusters: list[GeoCluster] = []
    cluster_id_by_pvz: dict[int, int] = {}
    for index, (_root, members) in enumerate(union_find.groups().items(), start=1):
        if len(members) < 2:
            continue
        members_sorted = sorted(members)
        cluster_pairs = [
            pair
            for pair in significant
            if pair.pvz_a in members_sorted and pair.pvz_b in members_sorted
        ]
        if not cluster_pairs:
            continue
        flagged_members = [pid for pid in members_sorted if neighbor_count.get(pid, 0) >= k]
        unprofitable = bool(flagged_members)
        names = ", ".join(pvz_by_id[pid].name for pid in members_sorted[:4])
        if unprofitable:
            recommendation = (
                f"Кластер {index} ({names}) содержит зоны с {k}+ пересечениями. "
                "Рекомендуется пересмотреть локацию или уменьшить радиус обслуживания."
            )
        else:
            recommendation = (
                f"Кластер {index} ({names}) имеет пересечения, но ниже порога K={k}."
            )
        cluster = GeoCluster(
            cluster_id=index,
            pvz_ids=members_sorted,
            size=len(members_sorted),
            overlap_count=len(cluster_pairs),
            unprofitable=unprofitable,
            recommendation=recommendation,
        )
        clusters.append(cluster)
        for pid in members_sorted:
            cluster_id_by_pvz[pid] = index

    unprofitable_zones: list[dict[str, object]] = []
    for pvz_id, count in sorted(neighbor_count.items()):
        if count >= k:
            zone = pvz_by_id[pvz_id]
            unprofitable_zones.append(
                {
                    "pvz_id": pvz_id,
                    "pvz_name": zone.name,
                    "overlaps_count": count,
                    "cluster_id": cluster_id_by_pvz.get(pvz_id),
                    "recommendation": (
                        f"Зона «{zone.name}» пересекается с {count} зонами (порог K={k}). "
                        "Локация считается невыгодной: рекомендуется изменить адрес или радиус."
                    ),
                }
            )

    messages: list[str] = []
    if not complete:
        messages.append("Нет ПВЗ с полными геоданными для анализа пересечений")
    elif not significant:
        messages.append("Пересечений зон выше заданного порога не обнаружено")
    if incomplete:
        messages.append(
            f"ПВЗ с неполными геоданными исключены из анализа: {len(incomplete)}"
        )

    return GeoAnalysis(
        zones=complete,
        pairs=pairs,
        clusters=clusters,
        unprofitable=unprofitable_zones,
        incomplete=incomplete,
        messages=messages,
    )
