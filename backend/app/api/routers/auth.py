from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.limits import client_ip, rate_limit
from app.api.schemas import Credentials, ProvidersResponse, TokenResponse, UserResponse
from app.core import config
from app.core.security import DUMMY_HASH, create_access_token, verify_password
from app.db.models import User
from app.db.session import get_db
from app.services import audit, users

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.get("/providers", response_model=ProvidersResponse)
def providers():
    """Tell the frontend which OAuth providers are configured."""
    return ProvidersResponse(github=bool(config.GITHUB_CLIENT_ID and config.GITHUB_CLIENT_SECRET))


@router.post("/register", response_model=TokenResponse, status_code=201,
             dependencies=[Depends(rate_limit("register", *config.REGISTER_LIMIT))])
def register(body: Credentials, request: Request, db: Session = Depends(get_db)):
    if users.get_user_by_username(db, body.username):
        raise HTTPException(409, "That username is taken")
    try:
        user = users.create_user(db, body.username, body.password)
        audit.add(db, "auth.register", actor=user, ip=client_ip(request))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That username is taken")
    return TokenResponse(access_token=create_access_token(user.id))


@router.post("/login", response_model=TokenResponse,
             dependencies=[Depends(rate_limit("login", *config.LOGIN_LIMIT))])
def login(body: Credentials, request: Request, db: Session = Depends(get_db)):
    user = users.get_user_by_username(db, body.username)
    # Always run a hash check, even if the user doesn't exist, so timing stays identical.
    stored_hash = user.password_hash if user and user.password_hash else DUMMY_HASH
    valid = verify_password(body.password, stored_hash)
    if not user or not user.password_hash or not valid:
        audit.add(db, "auth.login_failed", ip=client_ip(request), detail=f"username={body.username}")
        db.commit()
        raise HTTPException(401, "Incorrect username or password")
    audit.add(db, "auth.login", actor=user, ip=client_ip(request))
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return UserResponse(id=user.id, username=user.username, role=user.role)
