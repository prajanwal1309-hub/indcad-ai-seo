from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ArticleStatus


class FAQItem(BaseModel):
    question: str
    answer: str


class TableItem(BaseModel):
    title: str
    headers: list[str]
    rows: list[list[str]]


class ListItem(BaseModel):
    title: str
    items: list[str]


class GeneratedArticleContent(BaseModel):
    """Structured content returned directly from the AI Content Writer service."""
    seo_title: str
    slug: str
    meta_description: str
    meta_keywords: str | None = None

    introduction: str
    body: str
    subheadings: list[str] = Field(default_factory=list)
    tables: list[TableItem] = Field(default_factory=list)
    lists: list[ListItem] = Field(default_factory=list)
    faqs: list[FAQItem] = Field(default_factory=list)
    conclusion: str | None = None
    cta: str | None = None

    json_ld_schema: dict[str, Any] | None = None
    image_prompt: str | None = None

    instagram_caption: str | None = None
    facebook_caption: str | None = None
    linkedin_post: str | None = None
    twitter_thread: list[str] = Field(default_factory=list)
    pinterest_description: str | None = None
    youtube_description: str | None = None
    email_newsletter_html: str | None = None


class GeneratedArticleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    news_article_id: int | None
    seo_title: str
    slug: str
    meta_description: str
    meta_keywords: str | None
    introduction: str
    body: str
    subheadings: list | None
    tables: list | None
    lists: list | None
    faqs: list | None
    conclusion: str | None
    cta: str | None
    json_ld_schema: dict | None
    image_prompt: str | None
    category: str | None
    page_type: str | None
    wordpress_post_id: int | None
    status: ArticleStatus
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class GeneratedArticleListResponse(BaseModel):
    total: int
    items: list[GeneratedArticleRead]


class ArticleGenerateRequest(BaseModel):
    news_article_id: int | None = None
    topic: str | None = None
    category: str | None = None
    page_type: str | None = None
    target_keyword: str | None = None
