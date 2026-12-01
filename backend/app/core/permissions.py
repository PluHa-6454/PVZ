from __future__ import annotations

from typing import Any

from sqlalchemy import Select

from app.core.errors import AppError, FORBIDDEN

OPERATOR = "operator"
PVZ_ADMIN = "pvz_admin"
SUPERVISOR = "supervisor"
ANALYST = "analyst"
FINANCE = "finance"
GEOANALYST = "geoanalyst"

ALL_ROLES = (OPERATOR, PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE, GEOANALYST)

ROLE_LABELS = {
    OPERATOR: "Оператор ПВЗ",
    PVZ_ADMIN: "Администратор ПВЗ",
    SUPERVISOR: "Супервайзер региона",
    ANALYST: "Операционный аналитик",
    FINANCE: "Финансовый контролёр",
    GEOANALYST: "Геоаналитик",
}

# Роли, которым доступны отчёты по загрузке
LOAD_REPORT_ROLES = (OPERATOR, PVZ_ADMIN, SUPERVISOR, ANALYST, FINANCE)
# Роли с полным/региональным доступом к отчётам
REGION_REPORT_ROLES = (SUPERVISOR, ANALYST, FINANCE)
# Права на геоаналитику (ТЗ, п. 3.17)
GEO_READ_ROLES = (SUPERVISOR, ANALYST, GEOANALYST)
GEO_EXPORT_ROLES = (ANALYST, GEOANALYST, SUPERVISOR)
GEO_FULL_ROLES = (GEOANALYST,)
GEO_VIEW_REGION_ROLES = (SUPERVISOR,)


def ensure_role(user: Any, *roles: str) -> None:
    if getattr(user, "role", None) not in roles:
        raise AppError(
            FORBIDDEN,
            "Недостаточно прав для выполнения операции",
            403,
            {"required_roles": list(roles), "current_role": getattr(user, "role", None)},
        )


def ensure_same_pvz(user: Any, pvz_id: int) -> None:
    role = getattr(user, "role", None)
    user_pvz = getattr(user, "pvz_id", None)
    if role in (OPERATOR, PVZ_ADMIN) and user_pvz != pvz_id:
        raise AppError(FORBIDDEN, "Доступ к другому ПВЗ запрещён", 403)


def ensure_region(user: Any, region: str) -> None:
    if getattr(user, "role", None) == SUPERVISOR and getattr(user, "region", None) != region:
        raise AppError(FORBIDDEN, "Доступ к другому региону запрещён", 403)


def apply_pvz_scope(stmt: Select, user: Any, model: Any) -> Select:
    """Ограничивает выборку ПВЗ в зависимости от роли."""
    role = getattr(user, "role", None)
    if role in (OPERATOR, PVZ_ADMIN):
        stmt = stmt.where(model.id == getattr(user, "pvz_id", None))
    elif role == SUPERVISOR:
        stmt = stmt.where(model.region == getattr(user, "region", None))
    return stmt


def scope_region(user: Any, requested: str | None) -> str | None:
    """Для супервайзера регион принудительно ограничен своим."""
    if getattr(user, "role", None) == SUPERVISOR:
        own = getattr(user, "region", None)
        if requested is not None and requested != own:
            raise AppError(FORBIDDEN, "Доступ к другому региону запрещён", 403)
        return own
    return requested


def can_view_audit(user: Any) -> bool:
    return getattr(user, "role", None) in (FINANCE, PVZ_ADMIN)
