from __future__ import annotations

import json
from datetime import datetime, UTC
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import NOT_FOUND, AppError
from app.models.pvz import Pvz
from app.schemas.zones import (
    GeoUpdateRequest,
    GeoUpdateResponse,
    UnprofitableZoneOut,
    ZoneAnalyzeResponse,
    ZoneClusterOut,
    ZoneOut,
    ZonePairOut,
    ZoneAnalyzeRequest,
    ZonesResponse,
)
from app.services.audit_service import add_audit
from app.services.csv_exporter import rows_to_csv
from app.services.geo_analyzer import GeoAnalysis, analyze_zones, zone_from_pvz
from app.use_cases.common import resolve_pvz_list

ZONE_EXPORT_HEADERS = [
    "pvz_id",
    "name",
    "region",
    "lat",
    "lon",
    "radius_m",
    "geo_complete",
    "overlaps_count",
    "max_overlap_share",
    "cluster_id",
    "unprofitable",
    "recommendation",
]


class GeoZonesUseCase:
    """UC5 — API-карта зон, анализ пересечений и гео-отчёт."""

    def __init__(self, db: Session, user: Any, correlation_id: str = ""):
        self.db = db
        self.user = user
        self.correlation_id = correlation_id

    def list_zones(
        self, *, region: str | None = None, pvz_id: int | None = None
    ) -> ZonesResponse:
        pvz_list = resolve_pvz_list(self.db, self.user, pvz_id=pvz_id, region=region)
        zones = [self._zone_out(zone_from_pvz(pvz)) for pvz in pvz_list]
        return ZonesResponse(
            items=[zone for zone in zones if zone.geo_complete],
            incomplete=[zone for zone in zones if not zone.geo_complete],
        )

    def analyze(self, payload: ZoneAnalyzeRequest) -> ZoneAnalyzeResponse:
        pvz_list = resolve_pvz_list(
            self.db, self.user, region=payload.region
        )
        if payload.pvz_ids:
            requested = set(payload.pvz_ids)
            pvz_list = [pvz for pvz in pvz_list if pvz.id in requested]
            if not pvz_list:
                raise AppError(NOT_FOUND, "ПВЗ для анализа не найдены", 404)
        zones = [zone_from_pvz(pvz) for pvz in pvz_list]
        analysis = analyze_zones(zones, threshold=payload.threshold, k=payload.k)
        return self._analysis_out(analysis, payload.threshold, payload.k)

    def export(
        self,
        *,
        region: str | None,
        pvz_id: int | None,
        export_format: str,
        threshold: float,
        k: int,
    ) -> tuple[str, str, int]:
        pvz_list = resolve_pvz_list(self.db, self.user, pvz_id=pvz_id, region=region)
        analysis = analyze_zones(
            [zone_from_pvz(pvz) for pvz in pvz_list], threshold=threshold, k=k
        )
        rows = self._export_rows(analysis)
        if export_format == "json":
            payload = json.dumps(
                {
                    "generated_at": datetime.now(UTC).isoformat(),
                    "threshold": threshold,
                    "k": k,
                    "items": [
                        dict(zip(ZONE_EXPORT_HEADERS, row, strict=False)) for row in rows
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
            content_type = "application/json; charset=utf-8"
            extension = "json"
        else:
            payload = rows_to_csv(ZONE_EXPORT_HEADERS, rows)
            content_type = "text/csv; charset=utf-8"
            extension = "csv"
        add_audit(
            self.db,
            user=self.user,
            entity="export",
            action="export",
            pvz_id=pvz_id,
            new_values={
                "format": export_format,
                "report": "zones",
                "region": region,
                "threshold": threshold,
                "k": k,
                "rows": len(rows),
            },
            correlation_id=self.correlation_id,
        )
        self.db.commit()
        return payload, f"zones.{extension}", content_type

    def update_geo(self, pvz_id: int, payload: GeoUpdateRequest) -> GeoUpdateResponse:
        pvz = self.db.get(Pvz, pvz_id)
        if pvz is None:
            raise AppError(NOT_FOUND, f"ПВЗ с id={pvz_id} не найден", 404)
        changes = payload.model_dump(exclude_unset=True)
        old = {
            "lat": pvz.lat,
            "lon": pvz.lon,
            "radius_m": pvz.radius_m,
            "geo_complete": pvz.geo_complete(),
        }
        for field, value in changes.items():
            setattr(pvz, field, value)
        self.db.flush()
        add_audit(
            self.db,
            user=self.user,
            entity="pvz_geo",
            action="update",
            entity_id=pvz.id,
            pvz_id=pvz.id,
            old_values=old,
            new_values={
                **changes,
                "geo_complete": pvz.geo_complete(),
            },
            correlation_id=self.correlation_id,
        )
        self.db.commit()
        self.db.refresh(pvz)
        return GeoUpdateResponse(zone=self._zone_out(zone_from_pvz(pvz)))

    def _zone_out(self, zone: Any) -> ZoneOut:
        return ZoneOut(
            pvz_id=zone.pvz_id,
            name=zone.name,
            region=zone.region,
            address=zone.address,
            lat=zone.lat,
            lon=zone.lon,
            radius_m=zone.radius_m,
            geo_complete=zone.geo_complete,
            missing_fields=zone.missing_fields,
        )

    def _analysis_out(
        self, analysis: GeoAnalysis, threshold: float, k: int
    ) -> ZoneAnalyzeResponse:
        return ZoneAnalyzeResponse(
            threshold=threshold,
            k=k,
            zones=[self._zone_out(zone) for zone in analysis.zones],
            pairs=[
                ZonePairOut(
                    pvz_a=pair.pvz_a,
                    pvz_a_name=pair.pvz_a_name,
                    pvz_b=pair.pvz_b,
                    pvz_b_name=pair.pvz_b_name,
                    distance_m=pair.distance_m,
                    overlap_area_m2=pair.overlap_area_m2,
                    overlap_share=pair.overlap_share,
                    above_threshold=pair.above_threshold,
                )
                for pair in analysis.pairs
            ],
            clusters=[
                ZoneClusterOut(
                    cluster_id=cluster.cluster_id,
                    pvz_ids=cluster.pvz_ids,
                    size=cluster.size,
                    overlap_count=cluster.overlap_count,
                    unprofitable=cluster.unprofitable,
                    recommendation=cluster.recommendation,
                )
                for cluster in analysis.clusters
            ],
            unprofitable=[
                UnprofitableZoneOut(**item) for item in analysis.unprofitable
            ],
            incomplete=[self._zone_out(zone) for zone in analysis.incomplete],
            messages=analysis.messages,
        )

    def _export_rows(self, analysis: GeoAnalysis) -> list[list[object]]:
        max_share: dict[int, float] = {}
        overlaps: dict[int, int] = {}
        cluster_by_pvz: dict[int, int] = {}
        for pair in analysis.pairs:
            if not pair.above_threshold:
                continue
            max_share[pair.pvz_a] = max(max_share.get(pair.pvz_a, 0), pair.overlap_share)
            max_share[pair.pvz_b] = max(max_share.get(pair.pvz_b, 0), pair.overlap_share)
            overlaps[pair.pvz_a] = overlaps.get(pair.pvz_a, 0) + 1
            overlaps[pair.pvz_b] = overlaps.get(pair.pvz_b, 0) + 1
        for cluster in analysis.clusters:
            for pvz_id in cluster.pvz_ids:
                cluster_by_pvz[pvz_id] = cluster.cluster_id
        flagged = {int(item["pvz_id"]) for item in analysis.unprofitable}
        recommendations = {
            int(item["pvz_id"]): str(item["recommendation"]) for item in analysis.unprofitable
        }

        rows: list[list[object]] = []
        for zone in analysis.zones + analysis.incomplete:
            rows.append(
                [
                    zone.pvz_id,
                    zone.name,
                    zone.region,
                    zone.lat,
                    zone.lon,
                    zone.radius_m,
                    "1" if zone.geo_complete else "0",
                    overlaps.get(zone.pvz_id, 0),
                    max_share.get(zone.pvz_id, 0),
                    cluster_by_pvz.get(zone.pvz_id),
                    "1" if zone.pvz_id in flagged else "0",
                    recommendations.get(zone.pvz_id, ""),
                ]
            )
        return rows
