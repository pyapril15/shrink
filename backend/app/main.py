"""
Application Entry Point

1. Configure middleware.
2. Register API routes.
3. Expose health check endpoints.
4. Provide public redirect endpoint.
"""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import FRONTEND_ORIGINS
from app.db.session import get_db

# FastAPI application instance.
app = FastAPI(
    title="Shrink URL Shortener",
    version="0.0.1",
)

# Allow frontend applications to access the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "Retry-After",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-Request-ID",
    ],
)


@app.get("/live", tags=["ops"])
def liveness():
    """
    Basic health check.
    Returns success if the application is running.
    """
    return {"status": "alive"}


@app.get("/ready", tags=["ops"])
@app.get("/health", tags=["ops"], include_in_schema=False)
def readiness(db: Session = Depends(get_db)):
    """
    Readiness health check.
    Verifies database connectivity before accepting traffic.
    """
    try:
        # Lightweight database connectivity check.
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )

    return {
        "status": "ok",
        "database": "up",
    }
