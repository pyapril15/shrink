"""Application entry point: middleware, routers, health checks, redirect route."""
import logging
import time
import uuid

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.limits import rate_limit
from app.api.routers import admin, assistant, auth, links, oauth, realtime
from app.core import config, metrics, redis_client
from app.core.logging import request_id_var, setup_logging
from app.db.session import get_db
from app.infra import cache, events
from app.services import analytics
from app.services import links as link_service

setup_logging()
log = logging.getLogger("app")
access_log = logging.getLogger("access")

app = FastAPI(title="Shrink", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Retry-After", "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-Request-ID"],
)

_QUIET = {"/livez", "/readyz", "/health", "/metrics"}


@app.middleware("http")
async def observe_requests(request: Request, call_next):
    """Attach a request ID, write an access log line, and record Prometheus metrics."""
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        elapsed = time.perf_counter() - started
        # Use the route template ("/{code}") not the raw path, so Prometheus doesn't get
        # one series per short code.
        route = getattr(request.scope.get("route"), "path", "unmatched")
        metrics.observe_http(request.method, route, status, elapsed)
        if route not in _QUIET:
            access_log.info(
                "%s %s %s", request.method, request.url.path, status,
                extra={
                    "method": request.method, "path": request.url.path,
                    "status": status, "duration_ms": round(elapsed * 1000, 1),
                },
            )
        request_id_var.reset(token)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        {"detail": "Internal server error", "request_id": request_id_var.get()},
        status_code=500,
    )


app.include_router(auth.router)
app.include_router(oauth.router)
app.include_router(links.router)
app.include_router(assistant.router)
app.include_router(admin.router)
app.include_router(realtime.router)


@app.get("/livez", tags=["ops"])
def liveness():
    """Liveness probe — never touches dependencies. Keeps orchestrators from restarting a
    healthy container just because the database is temporarily slow."""
    return {"status": "alive"}


@app.get("/readyz", tags=["ops"])
@app.get("/health", tags=["ops"], include_in_schema=False)
def readiness(db: Session = Depends(get_db)):
    """Readiness probe — 503 if the database is unreachable so the load balancer
    stops routing here. Redis down is not a readiness failure (it's an optimisation)."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(503, "Database unavailable")
    return {"status": "ok", "database": "up", "cache": "up" if redis_client.is_up() else "down"}


@app.get("/metrics", tags=["ops"], include_in_schema=False)
def prometheus_metrics():
    backlog = events.stream_length()
    if backlog is not None:
        metrics.STREAM_LENGTH.set(backlog)
    body, content_type = metrics.render()
    return Response(body, media_type=content_type)


@app.get("/{code}", dependencies=[Depends(rate_limit("redirect", *config.REDIRECT_LIMIT))])
def redirect(code: str, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    """Public redirect — the hot path. No authentication required."""
    # Fast reject: real codes are short alphanumeric strings. This avoids a Redis or DB
    # hit for junk paths like /favicon.ico.
    if len(code) > 10 or not (code.isascii() and code.isalnum()):
        metrics.REDIRECTS.labels("not_found").inc()
        raise HTTPException(404, "Short link not found")

    entry = cache.lookup(code)
    if entry == cache.NOT_FOUND:
        metrics.REDIRECTS.labels("not_found").inc()
        raise HTTPException(404, "Short link not found")

    if entry is None:
        url = link_service.get_by_code(db, code)
        if not url:
            cache.store_missing(code)
            metrics.REDIRECTS.labels("not_found").inc()
            raise HTTPException(404, "Short link not found")
        if not url.is_active:
            metrics.REDIRECTS.labels("disabled").inc()
            raise HTTPException(410, "This link has been disabled")
        entry = {"id": url.id, "url": url.original_url}
        cache.store(code, entry)
        metrics.REDIRECTS.labels("cache_miss").inc()
    else:
        metrics.REDIRECTS.labels("cache_hit").inc()

    background.add_task(
        analytics.record_click,
        entry["id"],
        request.headers.get("referer"),
        request.headers.get("user-agent"),
        request_id_var.get(),
    )
    return RedirectResponse(entry["url"], status_code=307)
