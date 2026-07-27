"""FastAPI application entry point for the Revue.ai backend."""

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from api.routes.admin import router as admin_router
from api.routes.payments import router as payments_router, webhook_router as stripe_webhook_router
from api.routes.user import router as user_router
from api.routes.job_postings import router as job_postings_router
from api.routes.report import router as report_router
from api.routes.resume import router as resume_router
from api.routes.share import router as share_router
from api.services.database import check_database_ready, cleanup_orphan_job_batches, initialize_database
from api.services.logging_utils import configure_logging
from api.services.monitoring import setup_sentry
from api.services.request_context import get_request_id, set_request_id
from api.services.rate_limit import limiter, rate_limits_enabled
from api.services.settings import get_settings


class RequestIdLogFilter(logging.Filter):
    """Inject request_id from request context into log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id() or "-"
        return True


configure_logging(level="INFO")
logging.getLogger().addFilter(RequestIdLogFilter())
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create the backend application with route registration and local CORS."""
    settings = get_settings()

    app = FastAPI(
        title="Revue.ai API",
        version="0.1.0",
        description=(
            "Production API for Revue.ai resume analysis workflows."
        ),
        docs_url="/docs" if settings.expose_openapi_docs else None,
        redoc_url="/redoc" if settings.expose_openapi_docs else None,
        openapi_url="/openapi.json" if settings.expose_openapi_docs else None,
    )

    setup_sentry(settings.app_env)

    limiter.enabled = rate_limits_enabled()
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_origin_regex=settings.cors_allow_origin_regex,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Report-Tier", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_body_size_limit_middleware(request: Request, call_next):
        if request.method in {"POST", "PUT", "PATCH"}:
            content_length = request.headers.get("content-length")
            if content_length:
                try:
                    body_bytes = int(content_length)
                except ValueError:
                    body_bytes = 0
                if body_bytes > settings.max_request_body_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "detail": (
                                f"Request body exceeds the maximum size of "
                                f"{settings.max_request_body_bytes} bytes."
                            ),
                        },
                    )

        return await call_next(request)

    @app.middleware("http")
    async def correlation_id_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        set_request_id(request_id)
        start = time.perf_counter()

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "request_complete method=%s path=%s status=%s duration_ms=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    @app.get("/health", tags=["system"])
    def healthcheck() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "revue-backend",
        }

    @app.get("/ready", tags=["system"])
    def readiness() -> JSONResponse:
        db_ready = check_database_ready()
        status_code = 200 if db_ready else 503
        payload = {
            "status": "ready" if db_ready else "not_ready",
            "service": "revue-backend",
            "checks": {
                "database": "ok" if db_ready else "error",
            },
        }
        return JSONResponse(status_code=status_code, content=payload)

    @app.get("/", tags=["system"])
    def root() -> dict[str, str]:
        payload = {
            "name": "Revue.ai API",
        }
        if settings.expose_openapi_docs:
            payload["docs"] = "/docs"
        return payload

    app.include_router(user_router, prefix="/api")
    app.include_router(job_postings_router, prefix="/api")
    app.include_router(resume_router, prefix="/api")
    app.include_router(share_router, prefix="/api")
    app.include_router(report_router, prefix="/api")
    app.include_router(admin_router, prefix="/api")
    app.include_router(payments_router, prefix="/api")
    app.include_router(stripe_webhook_router, prefix="/api")

    @app.on_event("startup")
    def setup_database() -> None:
        """Ensure local PostgreSQL tables exist before serving requests."""
        logger.info("Applying database migrations at startup")
        initialize_database()
        deleted = cleanup_orphan_job_batches(max_age_hours=settings.orphan_job_batch_ttl_hours)
        if deleted:
            logger.info("Startup orphan cleanup removed %d stale job batch(es)", deleted)
        logger.info("Database migrations complete")

    return app


app = create_app()