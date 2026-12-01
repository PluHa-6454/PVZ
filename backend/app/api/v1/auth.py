from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_correlation_id, get_current_user
from app.core.errors import UNAUTHORIZED, AppError
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserOut
from app.services.audit_service import add_audit

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError(UNAUTHORIZED, "Неверный логин или пароль", 401)
    if not user.is_active:
        raise AppError(UNAUTHORIZED, "Пользователь отключён", 401)
    token, expires_in = create_access_token(
        user_id=user.id,
        username=user.username,
        role=user.role,
        pvz_id=user.pvz_id,
        region=user.region,
        token_version=user.token_version,
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserOut.model_validate(user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> Response:
    add_audit(
        db,
        user=user,
        entity="auth",
        action="logout",
        entity_id=user.id,
        pvz_id=user.pvz_id,
        correlation_id=correlation_id,
    )
    # Инкремент версии отзывает все ранее выданные JWT этого пользователя.
    user.token_version = (user.token_version or 0) + 1
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)
