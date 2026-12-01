from __future__ import annotations

from pydantic import BaseModel, Field


class ZoneOut(BaseModel):
    pvz_id: int
    name: str
    region: str
    address: str = ""
    lat: float | None = None
    lon: float | None = None
    radius_m: float | None = None
    geo_complete: bool
    missing_fields: list[str] = Field(default_factory=list)


class ZonesResponse(BaseModel):
    items: list[ZoneOut]
    incomplete: list[ZoneOut]


class ZoneAnalyzeRequest(BaseModel):
    region: str | None = None
    pvz_ids: list[int] | None = None
    threshold: float = Field(default=0.3, ge=0.0, le=1.0)
    k: int = Field(default=3, ge=1, le=100)


class ZonePairOut(BaseModel):
    pvz_a: int
    pvz_a_name: str
    pvz_b: int
    pvz_b_name: str
    distance_m: float
    overlap_area_m2: float
    overlap_share: float
    above_threshold: bool


class ZoneClusterOut(BaseModel):
    cluster_id: int
    pvz_ids: list[int]
    size: int
    overlap_count: int
    unprofitable: bool
    recommendation: str


class UnprofitableZoneOut(BaseModel):
    pvz_id: int
    pvz_name: str
    overlaps_count: int
    cluster_id: int | None = None
    recommendation: str


class ZoneAnalyzeResponse(BaseModel):
    threshold: float
    k: int
    zones: list[ZoneOut]
    pairs: list[ZonePairOut]
    clusters: list[ZoneClusterOut]
    unprofitable: list[UnprofitableZoneOut]
    incomplete: list[ZoneOut]
    messages: list[str] = Field(default_factory=list)


class GeoUpdateRequest(BaseModel):
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    radius_m: float | None = Field(default=None, gt=0)


class GeoUpdateResponse(BaseModel):
    zone: ZoneOut
    message: str = "Геоданные обновлены"
