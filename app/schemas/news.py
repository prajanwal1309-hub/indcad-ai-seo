from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import NewsStatus


class NewsArticleBase(BaseModel):
    title: str
    url: str
    source: str
    source_key: str
    category: str = "general"
    published_at: datetime | None = None
    summary: str | None = None


class NewsArticleCreate(NewsArticleBase):
    pass


class NewsArticleRead(NewsArticleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: NewsStatus
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class NewsArticleListResponse(BaseModel):
    total: int
    items: list[NewsArticleRead]
