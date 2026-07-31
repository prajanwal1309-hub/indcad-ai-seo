from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import ArticleStatus


class GeneratedArticle(Base):
    __tablename__ = "generated_articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    news_article_id: Mapped[int | None] = mapped_column(
        ForeignKey("news_articles.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Core SEO fields
    seo_title: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), nullable=False, unique=True, index=True)
    meta_description: Mapped[str] = mapped_column(String(500), nullable=False)
    meta_keywords: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # Content sections
    introduction: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    subheadings: Mapped[list | None] = mapped_column(JSON, nullable=True)
    tables: Mapped[list | None] = mapped_column(JSON, nullable=True)
    lists: Mapped[list | None] = mapped_column(JSON, nullable=True)
    faqs: Mapped[list | None] = mapped_column(JSON, nullable=True)
    conclusion: Mapped[str | None] = mapped_column(Text, nullable=True)
    cta: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Schema / structured data
    json_ld_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Image prompt used for Module 6
    image_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Social captions generated alongside the article
    instagram_caption: Mapped[str | None] = mapped_column(Text, nullable=True)
    facebook_caption: Mapped[str | None] = mapped_column(Text, nullable=True)
    linkedin_post: Mapped[str | None] = mapped_column(Text, nullable=True)
    twitter_thread: Mapped[list | None] = mapped_column(JSON, nullable=True)
    pinterest_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    youtube_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    email_newsletter_html: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Category / program-based grouping for programmatic SEO pages
    category: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    page_type: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

    wordpress_post_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    status: Mapped[ArticleStatus] = mapped_column(
        Enum(ArticleStatus, name="article_status_enum", values_callable=lambda e: [m.value for m in e]),
        default=ArticleStatus.DRAFT, nullable=False, index=True
    )

    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    news_article: Mapped["NewsArticle"] = relationship(back_populates="generated_articles")
    images: Mapped[list["Image"]] = relationship(back_populates="generated_article", cascade="all, delete-orphan")
    social_posts: Mapped[list["SocialPost"]] = relationship(
        back_populates="generated_article", cascade="all, delete-orphan"
    )
    publish_history: Mapped[list["PublishHistory"]] = relationship(
        back_populates="generated_article", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<GeneratedArticle id={self.id} slug={self.slug!r} status={self.status}>"