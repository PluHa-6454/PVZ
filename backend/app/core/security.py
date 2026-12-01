from __future__ import annotations

from datetime import datetime, timedelta, UTC
from typing import Any

import bcrypt
import jwt

from app.core.config import settings
from app.core.errors import AppError, UNAUTHORIZED


def _password_bytes(password: str) -> bytes:
    # bcrypt ограничен 72 байтами; обрезаем, чтобы не получить ValueError.
    return password.encode("utf-8")[:72]


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(_password_bytes(password), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(_password_bytes(password), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    *,
    user_id: int,
    username: str,
    role: str,
    pvz_id: int | None,
    region: str | None,
    token_version: int = 0,
) -> tuple[str, int]:
    expires_in = settings.access_token_expire_minutes * 60
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "pvz_id": pvz_id,
        "region": region,
        "ver": token_version,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    return token, expires_in


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise AppError(UNAUTHORIZED, "Срок действия токена истёк", 401) from exc
    except jwt.InvalidTokenError as exc:
        raise AppError(UNAUTHORIZED, "Некорректный токен", 401) from exc
