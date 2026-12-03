"""Request/response shapes. Validation happens here before any business logic runs."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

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


class AssistantTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


class AssistantChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)
    history: list[AssistantTurn] = Field(default_factory=list, max_length=8)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


class AssistantAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["create_link", "delete_link"]
    reason: str = Field(min_length=1, max_length=400)
    url: str | None = None
    short_code: str | None = None


class AssistantChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)
    actions: list[AssistantAction] = Field(default_factory=list, max_length=3)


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
