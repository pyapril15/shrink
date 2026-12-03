"""GitHub OAuth 2.0 — authorization-code flow.

Flow:
  1. GET /login      → redirect to GitHub with a random `state` stored in an httpOnly cookie
  2. GET /callback   → verify state == cookie (prevents login CSRF), exchange code for token
                       on the server, read the GitHub profile, find or create our user
  3. Redirect to the SPA with our JWT in the URL fragment (#token=...) — fragments are
     never sent to servers or written to access logs

Disabled (404) unless both GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET are set.
Register callback URL: <BASE_URL>/api/v1/auth/github/callback
"""
import logging
import re
import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.limits import client_ip, rate_limit
from app.core import config
from app.core.security import create_access_token
from app.db.session import get_db
from app.services import audit, users

log = logging.getLogger("oauth")

router = APIRouter(
    prefix="/api/v1/auth/github",
    tags=["oauth"],
    dependencies=[Depends(rate_limit("oauth", *config.LOGIN_LIMIT))],
)

_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
_TOKEN_URL = "https://github.com/login/oauth/access_token"
_USER_URL = "https://api.github.com/user"
_STATE_COOKIE = "oauth_state"


class OAuthError(Exception):
    pass


def _enabled() -> bool:
    return bool(config.GITHUB_CLIENT_ID and config.GITHUB_CLIENT_SECRET)


def _callback_uri() -> str:
    return f"{config.BASE_URL}/api/v1/auth/github/callback"


def fetch_github_profile(code: str) -> dict:
    """Exchange the one-time code for a token and return the GitHub user's id and login.

    Kept as a standalone function so tests can monkeypatch it without hitting GitHub.
    """
    with httpx.Client(timeout=10) as http:
        token_resp = http.post(
            _TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": config.GITHUB_CLIENT_ID,
                "client_secret": config.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": _callback_uri(),
            },
        )
        access_token = token_resp.json().get("access_token")
        if not access_token:
            raise OAuthError("GitHub did not return an access token")
        user_resp = http.get(
            _USER_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        user_resp.raise_for_status()
        data = user_resp.json()
        return {"id": str(data["id"]), "login": str(data["login"])}


def _unique_username(db: Session, login: str) -> str:
    base = ("gh_" + re.sub(r"[^A-Za-z0-9_]", "_", login))[:27].lower()
    candidate, n = base, 1
    while users.get_user_by_username(db, candidate):
        n += 1
        candidate = f"{base}_{n}"[:30]
    return candidate


def _fail(reason: str) -> RedirectResponse:
    resp = RedirectResponse(f"{config.FRONTEND_URL}/#error={reason}", status_code=302)
    resp.delete_cookie(_STATE_COOKIE)
    return resp


@router.get("/login")
def github_login():
    if not _enabled():
        raise HTTPException(404, "GitHub login is not configured")
    state = secrets.token_urlsafe(24)
    params = urlencode({
        "client_id": config.GITHUB_CLIENT_ID,
        "redirect_uri": _callback_uri(),
        "scope": "read:user",
        "state": state,
    })
    resp = RedirectResponse(f"{_AUTHORIZE_URL}?{params}", status_code=302)
    resp.set_cookie(
        _STATE_COOKIE, state,
        max_age=600, httponly=True, samesite="lax", secure=config.COOKIE_SECURE,
    )
    return resp


@router.get("/callback")
def github_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    db: Session = Depends(get_db),
):
    if not _enabled():
        raise HTTPException(404, "GitHub login is not configured")
    cookie_state = request.cookies.get(_STATE_COOKIE)
    if not (code and state and cookie_state and secrets.compare_digest(state, cookie_state)):
        return _fail("invalid_state")
    try:
        profile = fetch_github_profile(code)
    except (httpx.HTTPError, OAuthError, KeyError, ValueError):
        log.warning("GitHub login failed", exc_info=True)
        return _fail("github_failed")

    user = users.get_user_by_github_id(db, profile["id"])
    if user is None:
        user = users.create_user(db, _unique_username(db, profile["login"]), github_id=profile["id"])
    audit.add(db, "auth.oauth_login", actor=user, ip=client_ip(request), detail="provider=github")
    db.commit()

    resp = RedirectResponse(
        f"{config.FRONTEND_URL}/#token={create_access_token(user.id)}", status_code=302
    )
    resp.delete_cookie(_STATE_COOKIE)
    return resp
