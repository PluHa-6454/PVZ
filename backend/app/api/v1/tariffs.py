from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_correlation_id, require_roles
from app.core.permissions import FINANCE, PVZ_ADMIN
from app.db.session import get_db
from app.models.user import User
from app.schemas.tariffs import (
    AuditLogListResponse,
    AuditLogOut,
    CostCreate,
    CostListResponse,
    CostOut,
    CostUpdate,
    TariffCreate,
    TariffListResponse,
    TariffOut,
)
from app.use_cases.uc7_tariffs_costs import TariffsCostsUseCase

router = APIRouter(tags=["UC7 · Тарифы и затраты"])


@router.get("/pvz/{pvz_id}/tariffs", response_model=TariffListResponse)
def list_tariffs(
    pvz_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
) -> TariffListResponse:
    return TariffListResponse(items=TariffsCostsUseCase(db, user).list_tariffs(pvz_id))


@router.post("/pvz/{pvz_id}/tariffs", response_model=TariffOut, status_code=201)
def create_tariff(
    pvz_id: int,
    payload: TariffCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
    correlation_id: str = Depends(get_correlation_id),
) -> TariffOut:
    return TariffsCostsUseCase(db, user, correlation_id).create_tariff(pvz_id, payload)


@router.get("/tariffs/{tariff_id}/history", response_model=AuditLogListResponse)
def tariff_history(
    tariff_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
) -> AuditLogListResponse:
    rows = TariffsCostsUseCase(db, user).tariff_history_rows(tariff_id)
    return AuditLogListResponse(
        items=[AuditLogOut.model_validate(row) for row in rows],
        total=len(rows),
        page=1,
        page_size=len(rows) or 1,
        pages=1 if rows else 0,
    )


@router.get("/pvz/{pvz_id}/costs", response_model=CostListResponse)
def list_costs(
    pvz_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
) -> CostListResponse:
    return CostListResponse(items=TariffsCostsUseCase(db, user).list_costs(pvz_id))


@router.post("/costs", response_model=CostOut, status_code=201)
def create_cost(
    payload: CostCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
    correlation_id: str = Depends(get_correlation_id),
) -> CostOut:
    return TariffsCostsUseCase(db, user, correlation_id).create_cost(payload)


@router.patch("/costs/{cost_id}", response_model=CostOut)
def update_cost(
    cost_id: int,
    payload: CostUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
    correlation_id: str = Depends(get_correlation_id),
) -> CostOut:
    return TariffsCostsUseCase(db, user, correlation_id).update_cost(cost_id, payload)


@router.delete("/costs/{cost_id}", status_code=204)
def delete_cost(
    cost_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(PVZ_ADMIN, FINANCE)),
    correlation_id: str = Depends(get_correlation_id),
) -> None:
    TariffsCostsUseCase(db, user, correlation_id).delete_cost(cost_id)
