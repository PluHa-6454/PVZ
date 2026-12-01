from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

ProblemStatus = Literal["NEW", "PROCESSED", "IGNORED"]


class ProblemRowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    correlation_id: str
    raw_payload: dict[str, Any] | None = None
    code: str
    message: str
    pvz_id: int | None = None
    ts: datetime | None = None
    status: str
    created_at: datetime


class ProblemRowListResponse(BaseModel):
    items: list[ProblemRowOut]
    total: int
    page: int
    page_size: int
    pages: int


class ProblemRowUpdate(BaseModel):
    status: ProblemStatus


class ProblemRowUpdateResponse(BaseModel):
    row: ProblemRowOut
    message: str = "Статус проблемной строки обновлён"
