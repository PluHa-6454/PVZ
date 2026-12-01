from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class Operation(Base):
    __tablename__ = "operations"
    __table_args__ = (
        CheckConstraint("type IN ('in', 'out', 'return')", name="ck_operation_type"),
        CheckConstraint("quantity > 0", name="ck_operation_quantity_positive"),
        Index("ix_operations_pvz_ts", "pvz_id", "ts"),
        Index("ix_operations_type", "type"),
        Index("ix_operations_ts", "ts"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    op_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    pvz_id: Mapped[int] = mapped_column(
        ForeignKey("pvz.id", ondelete="RESTRICT"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(8), nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
