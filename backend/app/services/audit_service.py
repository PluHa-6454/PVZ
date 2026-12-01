from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def _jsonable(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (date, datetime, Decimal)):
        return str(value)
    if isinstance(value, (str, int, float, bool)):
        return value
    return json.loads(json.dumps(value, default=str))


def add_audit(
    db: Session,
    *,
    user: Any,
    entity: str,
    action: str,
    entity_id: int | None = None,
    pvz_id: int | None = None,
    old_values: dict[str, Any] | None = None,
    new_values: dict[str, Any] | None = None,
    correlation_id: str | None = None,
) -> AuditLog:
    user_id = getattr(user, "id", None) or None
    row = AuditLog(
        entity=entity,
        entity_id=entity_id,
        pvz_id=pvz_id,
        action=action,
        user_id=user_id,
        old_values=_jsonable(old_values),
        new_values=_jsonable(new_values),
        correlation_id=correlation_id,
    )
    db.add(row)
    return row


def model_to_dict(model: Any, fields: list[str]) -> dict[str, Any]:
    return {field: getattr(model, field) for field in fields}
