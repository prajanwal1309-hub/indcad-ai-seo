from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import (
    ImageStatus,
    JobStatus,
    LogLevel,
    PublishAction,
    SocialPlatform,
    SocialStatus,
)


# ---------------- Images ----------------
class ImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    generated_article_id: int
    image_type: str
    prompt: str
    local_path: str | None
    wordpress_media_id: int | None
    wordpress_media_url: str | None
    width: int | None
    height: int | None
    alt_text: str | None
    status: ImageStatus
    error_message: str | None
    created_at: datetime


class ImageListResponse(BaseModel):
    total: int
    items: list[ImageRead]


# ---------------- Social Posts ----------------
class SocialPostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    generated_article_id: int
    platform: SocialPlatform
    content: str
    status: SocialStatus
    scheduled_at: datetime | None
    posted_at: datetime | None
    error_message: str | None
    created_at: datetime


class SocialPostListResponse(BaseModel):
    total: int
    items: list[SocialPostRead]


# ---------------- Logs ----------------
class LogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    level: LogLevel
    module: str
    message: str
    context: dict | None
    created_at: datetime


class LogListResponse(BaseModel):
    total: int
    items: list[LogRead]


# ---------------- Scheduled Jobs ----------------
class ScheduledJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_name: str
    status: JobStatus
    started_at: datetime | None
    finished_at: datetime | None
    articles_fetched: int
    articles_generated: int
    articles_published: int
    articles_failed: int
    summary: str | None
    error_message: str | None
    created_at: datetime


class ScheduledJobListResponse(BaseModel):
    total: int
    items: list[ScheduledJobRead]


# ---------------- Keywords ----------------
class KeywordCreate(BaseModel):
    keyword: str
    category: str | None = None
    search_volume: int | None = None
    difficulty: int | None = None
    is_active: bool = True


class KeywordRead(KeywordCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class KeywordListResponse(BaseModel):
    total: int
    items: list[KeywordRead]


# ---------------- Internal Links ----------------
class InternalLinkCreate(BaseModel):
    keyword: str
    url: str
    max_per_article: int = 1
    is_active: bool = True


class InternalLinkRead(InternalLinkCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class InternalLinkListResponse(BaseModel):
    total: int
    items: list[InternalLinkRead]


# ---------------- Publish History ----------------
class PublishHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    generated_article_id: int
    action: PublishAction
    wordpress_post_id: int | None
    wordpress_url: str | None
    success: bool
    response_snippet: str | None
    error_message: str | None
    gsc_submitted: bool
    gsc_index_status: str | None
    created_at: datetime


class PublishRequest(BaseModel):
    generated_article_id: int
    status: str = "draft"  # "draft" or "publish"


# ---------------- Status ----------------
class PlatformStatus(BaseModel):
    app_name: str
    app_env: str
    database_connected: bool
    scheduler_enabled: bool
    scheduler_running: bool
    openai_configured: bool
    wordpress_configured: bool
    gsc_configured: bool
    ga4_configured: bool
    articles_today: int
    published_today: int
    pending_today: int
    failed_today: int
