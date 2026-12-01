from __future__ import annotations

from pydantic import BaseModel


class PvzOut(BaseModel):
    id: int
    name: str
    region: str
    address: str = ""
    capacity_per_hour: float | None = None
    lat: float | None = None
    lon: float | None = None
    radius_m: float | None = None
    geo_complete: bool = False
