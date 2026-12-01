from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class Tariff(Base):
    __tablename__ = "tariffs"
    __table_args__ = (
        CheckConstraint("tariff_in >= 0", name="ck_tariff_in_non_negative"),
        CheckConstraint("tariff_out >= 0", name="ck_tariff_out_non_negative"),
        CheckConstraint("tariff_return >= 0", name="ck_tariff_return_non_negative"),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="ck_tariff_valid_period"),
        Index("ix_tariffs_pvz_valid_from", "pvz_id", "valid_from"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    pvz_id: Mapped[int] = mapped_column(
        ForeignKey("pvz.id", ondelete="CASCADE"), nullable=False
    )
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    tariff_in: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    tariff_out: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    tariff_return: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
