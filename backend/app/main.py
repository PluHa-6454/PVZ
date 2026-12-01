from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app import __version__
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import AppError, INTERNAL_ERROR, VALIDATION_ERROR
from app.core.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.auto_create_tables:
        import app.models  # noqa: F401
        from app.db.base import Base
        from app.db.session import engine

        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Система мониторинга загрузки ПВЗ",
    version=__version__,
    description=(
        "Backend системы мониторинга и анализа почасовой загрузки ПВЗ.\n\n"
        "Реализованы UC1–UC7: операции ПВЗ, отчёт о загрузке, региональная сводка, "
        "CSV-экспорт, карта зон и анализ пересечений, финансовая эффективность, "
        "тарифы и статьи затрат. Доступ к данным ограничен ролью пользователя."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):  # noqa: ANN001
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    request.state.correlation_id = correlation_id
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response


def _error_payload(request: Request, code: str, message: str, details: object) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "correlation_id": getattr(request.state, "correlation_id", None),
        }
    }


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    logger.warning(
        "AppError code=%s status=%s correlation_id=%s message=%s",
        exc.code,
        exc.status_code,
        getattr(request.state, "correlation_id", None),
        exc.message,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(request, exc.code, exc.message, exc.details),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = [
        {
            "loc": [str(part) for part in error.get("loc", [])],
            "msg": error.get("msg", ""),
            "type": error.get("type", ""),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=_error_payload(
            request, VALIDATION_ERROR, "Ошибка валидации запроса", details
        ),
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
    logger.warning("IntegrityError correlation_id=%s: %s", getattr(request.state, "correlation_id", None), exc)
    return JSONResponse(
        status_code=409,
        content=_error_payload(
            request,
            "CONFLICT",
            "Нарушено ограничение целостности данных",
            {"hint": "Проверьте уникальность и ссылочную целостность"},
        ),
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "Unhandled error correlation_id=%s",
        getattr(request.state, "correlation_id", None),
    )
    return JSONResponse(
        status_code=500,
        content=_error_payload(
            request, INTERNAL_ERROR, "Внутренняя ошибка сервера", {}
        ),
    )


app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["Служебные"])
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": __version__,
        "docs": "/docs",
        "api": settings.api_v1_prefix,
    }
