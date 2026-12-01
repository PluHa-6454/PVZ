from __future__ import annotations

import uuid
from typing import Any

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError, UNAUTHORIZED
from app.core.permissions import ANALYST, ensure_role
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", str(uuid.uuid4()))


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise AppError(UNAUTHORIZED, "Требуется авторизация", 401)
    payload = decode_token(credentials.credentials)
    try:
        user_id = int(payload.get("sub", "0"))
    except (TypeError, ValueError) as exc:
        raise AppError(UNAUTHORIZED, "Некорректный токен", 401) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError(UNAUTHORIZED, "Пользователь не найден или отключён", 401)
    try:
        token_version = int(payload.get("ver", 0))
    except (TypeError, ValueError):
        token_version = -1
    if token_version != int(user.token_version or 0):
        raise AppError(UNAUTHORIZED, "Токен отозван, выполните вход заново", 401)
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        ensure_role(user, *roles)
        return user

    return dependency


def get_integration_user(
    x_api_key: str | None = Header(default=None, alias="X-Integration-Key"),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Any:
    """Доступ для 1С: сервисный API-ключ либо JWT пользователя с правом чтения."""
    if settings.integration_api_key and x_api_key == settings.integration_api_key:
        from types import SimpleNamespace

        return SimpleNamespace(
            id=0,
            username="1c-integration",
            role=ANALYST,
            pvz_id=None,
            region=None,
            is_active=True,
        )
    user = get_current_user(credentials, db)
    ensure_role(user, ANALYST, "finance", "pvz_admin", "supervisor")
    return user
