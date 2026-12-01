from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TariffCreate(BaseModel):
    valid_from: date
    valid_to: date | None = None
    tariff_in: float = Field(default=0, ge=0)
    tariff_out: float = Field(default=0, ge=0)
    tariff_return: float = Field(default=0, ge=0)


class TariffOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pvz_id: int
    valid_from: date
    valid_to: date | None = None
    tariff_in: float
    tariff_out: float
    tariff_return: float
    created_by: int | None = None
    created_at: datetime


class TariffListResponse(BaseModel):
    items: list[TariffOut]


class CostCreate(BaseModel):
    pvz_id: int
    name: str = Field(min_length=1, max_length=255)
    kind: str = Field(pattern="^(fixed|variable)$")
    amount: float = Field(ge=0)
    period_from: date
    period_to: date


class CostUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    kind: str | None = Field(default=None, pattern="^(fixed|variable)$")
    amount: float | None = Field(default=None, ge=0)
    period_from: date | None = None
    period_to: date | None = None


class CostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pvz_id: int
    name: str
    kind: str
    amount: float
    period_from: date
    period_to: date
    created_at: datetime


class CostListResponse(BaseModel):
    items: list[CostOut]


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity: str
    entity_id: int | None = None
    pvz_id: int | None = None
    action: str
    user_id: int | None = None
    changed_at: datetime
    old_values: dict[str, Any] | None = None
    new_values: dict[str, Any] | None = None
    correlation_id: str | None = None


class AuditLogListResponse(BaseModel):
    items: list[AuditLogOut]
    total: int
    page: int
    page_size: int
    pages: int
