from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class Pvz(Base):
    __tablename__ = "pvz"
    __table_args__ = (
        CheckConstraint("capacity_per_hour IS NULL OR capacity_per_hour > 0", name="ck_pvz_capacity_positive"),
        CheckConstraint("lat IS NULL OR (lat >= -90 AND lat <= 90)", name="ck_pvz_lat_range"),
        CheckConstraint("lon IS NULL OR (lon >= -180 AND lon <= 180)", name="ck_pvz_lon_range"),
        CheckConstraint("radius_m IS NULL OR radius_m > 0", name="ck_pvz_radius_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    region: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    address: Mapped[str] = mapped_column(Text, nullable=False, default="")
    capacity_per_hour: Mapped[float | None] = mapped_column(Float, nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    radius_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    def geo_complete(self) -> bool:
        return (
            self.lat is not None
            and self.lon is not None
            and self.radius_m is not None
            and -90 <= self.lat <= 90
            and -180 <= self.lon <= 180
            and self.radius_m > 0
        )

    def missing_geo_fields(self) -> list[str]:
        missing: list[str] = []
        if self.lat is None or not (-90 <= self.lat <= 90):
            missing.append("lat")
        if self.lon is None or not (-180 <= self.lon <= 180):
            missing.append("lon")
        if self.radius_m is None or self.radius_m <= 0:
            missing.append("radius_m")
        return missing
