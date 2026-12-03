"""Rate limiting as FastAPI dependencies. Counting lives in app/infra/ratelimit.py."""
from fastapi import Depends, HTTPException, Request, Response

from app.api.deps import get_current_user
from app.core import config, metrics
from app.infra import ratelimit


def client_ip(request: Request) -> str:
    if config.TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _enforce(name: str, ident: str, limit: int, window: int, response: Response) -> None:
    count, seconds_left = ratelimit.hit(f"rl:{name}:{ident}", window)
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(max(0, limit - count))
    if count > limit:
        metrics.RATE_LIMITED.labels(name).inc()
        raise HTTPException(
            429,
            detail=f"Too many requests. Try again in {seconds_left} seconds.",
            headers={"Retry-After": str(seconds_left)},
        )


def rate_limit(name: str, limit: int, window: int):
    """Per-IP limit. Use for public routes (login, register, redirect)."""
    def dependency(request: Request, response: Response) -> None:
        if config.RATE_LIMIT_ENABLED:
            _enforce(name, client_ip(request), limit, window, response)
    return dependency


def rate_limit_user(name: str, limit: int, window: int):
    """Per-user limit. Anonymous requests get 401 before hitting Redis."""
    def dependency(response: Response, user=Depends(get_current_user)) -> None:
        if config.RATE_LIMIT_ENABLED:
            _enforce(name, str(user.id), limit, window, response)
    return dependency
