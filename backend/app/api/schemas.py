"""Request/response shapes. Validation happens here before any business logic runs."""
from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl, field_validator

from app.services.validators import validate_target_url


class ShortenRequest(BaseModel):
    url: HttpUrl

    @field_validator("url")
    @classmethod
    def url_must_be_safe(cls, value: HttpUrl) -> HttpUrl:
        validate_target_url(str(value))
        return value


class UrlResponse(BaseModel):
    short_code: str
    short_url: str
    original_url: str
    click_count: int
    is_active: bool = True
    created_at: datetime


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)  # max_length stops CPU-burning long inputs


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str
    role: str


class ProvidersResponse(BaseModel):
    github: bool


class DayCount(BaseModel):
    date: str
    clicks: int


class LabelCount(BaseModel):
    label: str
    clicks: int


class AnalyticsResponse(BaseModel):
    total_clicks: int
    period_clicks: int
    period_days: int
    per_day: list[DayCount]
    referrers: list[LabelCount]
    devices: list[LabelCount]
    browsers: list[LabelCount]


class AdminUserResponse(BaseModel):
    id: int
    username: str
    role: str
    link_count: int
    created_at: datetime


class AuditLogResponse(BaseModel):
    id: int
    created_at: datetime
    actor: str | None
    action: str
    target: str | None
    ip: str | None
    detail: str | None
