from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class Cost(Base):
    __tablename__ = "costs"
    __table_args__ = (
        CheckConstraint("kind IN ('fixed', 'variable')", name="ck_cost_kind"),
        CheckConstraint("amount >= 0", name="ck_cost_amount_non_negative"),
        CheckConstraint("period_to >= period_from", name="ck_cost_period"),
        Index("ix_costs_pvz_period", "pvz_id", "period_from", "period_to"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    pvz_id: Mapped[int] = mapped_column(
        ForeignKey("pvz.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    period_from: Mapped[date] = mapped_column(Date, nullable=False)
    period_to: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
