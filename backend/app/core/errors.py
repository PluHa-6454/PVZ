from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Прикладная ошибка с единым кодом для API."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


# Коды проблемных строк (ТЗ, п. 3.6)
UNKNOWN_PVZ = "UNKNOWN_PVZ"
INVALID_TYPE = "INVALID_TYPE"
OUT_OF_SCHEDULE = "OUT_OF_SCHEDULE"
NO_SCHEDULE = "NO_SCHEDULE"
DUPLICATE_IGNORED = "DUPLICATE_IGNORED"
INVALID_QUANTITY = "INVALID_QUANTITY"
INVALID_SCHEDULE = "INVALID_SCHEDULE"

# Прочие коды
VALIDATION_ERROR = "VALIDATION_ERROR"
UNAUTHORIZED = "UNAUTHORIZED"
FORBIDDEN = "FORBIDDEN"
NOT_FOUND = "NOT_FOUND"
CONFLICT = "CONFLICT"
TARIFFS_MISSING = "TARIFFS_MISSING"
COSTS_INCOMPLETE = "COSTS_INCOMPLETE"
INTERNAL_ERROR = "INTERNAL_ERROR"
