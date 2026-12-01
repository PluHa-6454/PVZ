from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

OperationType = Literal["in", "out", "return"]


class OperationCreate(BaseModel):
    op_id: str = Field(min_length=1, max_length=64)
    pvz_id: int
    # Тип проверяется use case-ом, чтобы неверный тип попадал в problem_rows.
    type: str = Field(min_length=1, max_length=16)
    ts: datetime
    quantity: int = Field(default=1, ge=1)
    comment: str | None = Field(default=None, max_length=2000)


class OperationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    op_id: str
    pvz_id: int
    type: str
    ts: datetime
    quantity: int
    comment: str | None = None
    created_at: datetime


class OperationCreatedResponse(BaseModel):
    operation: OperationOut
    duplicate: bool = False
    message: str
    correlation_id: str


class OperationListResponse(BaseModel):
    items: list[OperationOut]
    total: int
    page: int
    page_size: int
    pages: int
