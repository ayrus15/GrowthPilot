import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.workflow_routes import router as workflow_router
from app.api.auth_routes import router as auth_router
from app.config import settings
from app.db import Base, engine
import app.models  # noqa: F401 - register metadata

app = FastAPI(title="GrowthPilot AI API", version="0.1.0")
logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(router)
app.include_router(workflow_router)
app.include_router(auth_router)


@app.on_event("startup")
def initialise_local_database() -> None:
    """Convenience for local SQLite only; production must run Alembic migrations."""
    if settings.environment == "production" and settings.auth_secret == "development-only-change-me":
        raise RuntimeError("AUTH_SECRET must be configured in production.")
    if settings.auto_create_local_schema and settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)


@app.middleware("http")
async def add_request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("request_failed request_id=%s path=%s", request_id, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred.", "request_id": request_id})
    response.headers["X-Request-ID"] = request_id
    logger.info("request_completed request_id=%s path=%s status=%s duration_ms=%d", request_id, request.url.path, response.status_code, (time.perf_counter() - started) * 1000)
    return response


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "growthpilot-api", "version": "0.1.0"}


@app.get("/ready")
def readiness_check():
    return {"status": "ready", "database": "configured"}
