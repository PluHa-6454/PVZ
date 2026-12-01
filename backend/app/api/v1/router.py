from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    audit,
    auth,
    finance,
    health,
    integration_1c,
    kpi,
    operations,
    problem_rows,
    pvz,
    reports,
    tariffs,
    zones,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(operations.router)
api_router.include_router(problem_rows.router)
api_router.include_router(pvz.router)
api_router.include_router(reports.router)
api_router.include_router(kpi.router)
api_router.include_router(zones.router)
api_router.include_router(finance.router)
api_router.include_router(tariffs.router)
api_router.include_router(audit.router)
api_router.include_router(integration_1c.router)
