"""initial schema - all core tables

Revision ID: 0001
Revises:
Create Date: 2026-07-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Use the Postgres-specific ENUM class with create_type=False so that
    # SQLAlchemy does NOT try to re-issue "CREATE TYPE ..." when these enum
    # objects are reused as column types in op.create_table() below.
    # The types are created exactly once, explicitly, in the loop right after.
    news_status_enum = PgEnum(
        "new", "extracted", "generated", "published", "failed", "skipped",
        name="news_status_enum", create_type=False,
    )
    article_status_enum = PgEnum(
        "draft", "ready", "published", "failed", "archived",
        name="article_status_enum", create_type=False,
    )
    image_status_enum = PgEnum(
        "pending", "generated", "uploaded", "failed",
        name="image_status_enum", create_type=False,
    )
    social_platform_enum = PgEnum(
        "instagram", "facebook", "linkedin", "twitter", "pinterest", "threads", "youtube", "email",
        name="social_platform_enum", create_type=False,
    )
    social_status_enum = PgEnum(
        "draft", "queued", "posted", "failed",
        name="social_status_enum", create_type=False,
    )
    job_status_enum = PgEnum(
        "scheduled", "running", "success", "failed",
        name="job_status_enum", create_type=False,
    )
    log_level_enum = PgEnum(
        "debug", "info", "warning", "error", "critical",
        name="log_level_enum", create_type=False,
    )
    publish_action_enum = PgEnum(
        "create", "update", "delete", "publish", "draft",
        name="publish_action_enum", create_type=False,
    )

    bind = op.get_bind()
    for e in (
        news_status_enum, article_status_enum, image_status_enum, social_platform_enum,
        social_status_enum, job_status_enum, log_level_enum, publish_action_enum,
    ):
        e.create(bind, checkfirst=True)

    op.create_table(
        "news_articles",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("source", sa.String(200), nullable=False),
        sa.Column("source_key", sa.String(100), nullable=False),
        sa.Column("category", sa.String(100), nullable=False, server_default="general"),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("summary", sa.Text, nullable=True),
        sa.Column("status", news_status_enum, nullable=False, server_default="new"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("url", name="uq_news_articles_url"),
    )
    op.create_index("ix_news_articles_url", "news_articles", ["url"])
    op.create_index("ix_news_articles_source", "news_articles", ["source"])
    op.create_index("ix_news_articles_source_key", "news_articles", ["source_key"])
    op.create_index("ix_news_articles_status", "news_articles", ["status"])

    op.create_table(
        "generated_articles",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("news_article_id", sa.Integer, sa.ForeignKey("news_articles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("seo_title", sa.String(300), nullable=False),
        sa.Column("slug", sa.String(300), nullable=False, unique=True),
        sa.Column("meta_description", sa.String(500), nullable=False),
        sa.Column("meta_keywords", sa.String(1000), nullable=True),
        sa.Column("introduction", sa.Text, nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("subheadings", sa.JSON, nullable=True),
        sa.Column("tables", sa.JSON, nullable=True),
        sa.Column("lists", sa.JSON, nullable=True),
        sa.Column("faqs", sa.JSON, nullable=True),
        sa.Column("conclusion", sa.Text, nullable=True),
        sa.Column("cta", sa.Text, nullable=True),
        sa.Column("json_ld_schema", sa.JSON, nullable=True),
        sa.Column("image_prompt", sa.Text, nullable=True),
        sa.Column("instagram_caption", sa.Text, nullable=True),
        sa.Column("facebook_caption", sa.Text, nullable=True),
        sa.Column("linkedin_post", sa.Text, nullable=True),
        sa.Column("twitter_thread", sa.JSON, nullable=True),
        sa.Column("pinterest_description", sa.Text, nullable=True),
        sa.Column("youtube_description", sa.Text, nullable=True),
        sa.Column("email_newsletter_html", sa.Text, nullable=True),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("page_type", sa.String(100), nullable=True),
        sa.Column("wordpress_post_id", sa.Integer, nullable=True),
        sa.Column("status", article_status_enum, nullable=False, server_default="draft"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_generated_articles_news_article_id", "generated_articles", ["news_article_id"])
    op.create_index("ix_generated_articles_slug", "generated_articles", ["slug"])
    op.create_index("ix_generated_articles_category", "generated_articles", ["category"])
    op.create_index("ix_generated_articles_page_type", "generated_articles", ["page_type"])
    op.create_index("ix_generated_articles_wordpress_post_id", "generated_articles", ["wordpress_post_id"])
    op.create_index("ix_generated_articles_status", "generated_articles", ["status"])

    op.create_table(
        "images",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("generated_article_id", sa.Integer, sa.ForeignKey("generated_articles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("image_type", sa.String(50), nullable=False),
        sa.Column("prompt", sa.Text, nullable=False),
        sa.Column("local_path", sa.String(500), nullable=True),
        sa.Column("wordpress_media_id", sa.Integer, nullable=True),
        sa.Column("wordpress_media_url", sa.String(1000), nullable=True),
        sa.Column("width", sa.Integer, nullable=True),
        sa.Column("height", sa.Integer, nullable=True),
        sa.Column("alt_text", sa.String(300), nullable=True),
        sa.Column("status", image_status_enum, nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_images_generated_article_id", "images", ["generated_article_id"])
    op.create_index("ix_images_status", "images", ["status"])

    op.create_table(
        "social_posts",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("generated_article_id", sa.Integer, sa.ForeignKey("generated_articles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform", social_platform_enum, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("status", social_status_enum, nullable=False, server_default="draft"),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_social_posts_generated_article_id", "social_posts", ["generated_article_id"])
    op.create_index("ix_social_posts_platform", "social_posts", ["platform"])
    op.create_index("ix_social_posts_status", "social_posts", ["status"])

    op.create_table(
        "scheduled_jobs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("job_name", sa.String(200), nullable=False),
        sa.Column("status", job_status_enum, nullable=False, server_default="scheduled"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("articles_fetched", sa.Integer, nullable=False, server_default="0"),
        sa.Column("articles_generated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("articles_published", sa.Integer, nullable=False, server_default="0"),
        sa.Column("articles_failed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("summary", sa.Text, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scheduled_jobs_job_name", "scheduled_jobs", ["job_name"])
    op.create_index("ix_scheduled_jobs_status", "scheduled_jobs", ["status"])

    op.create_table(
        "logs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("level", log_level_enum, nullable=False),
        sa.Column("module", sa.String(200), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("context", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_logs_level", "logs", ["level"])
    op.create_index("ix_logs_module", "logs", ["module"])
    op.create_index("ix_logs_created_at", "logs", ["created_at"])

    op.create_table(
        "keywords",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("keyword", sa.String(300), nullable=False),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("search_volume", sa.Integer, nullable=True),
        sa.Column("difficulty", sa.Integer, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("keyword", name="uq_keywords_keyword"),
    )
    op.create_index("ix_keywords_keyword", "keywords", ["keyword"])
    op.create_index("ix_keywords_category", "keywords", ["category"])

    op.create_table(
        "internal_links",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("keyword", sa.String(300), nullable=False),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("max_per_article", sa.Integer, nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_internal_links_keyword", "internal_links", ["keyword"])

    op.create_table(
        "publish_history",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("generated_article_id", sa.Integer, sa.ForeignKey("generated_articles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", publish_action_enum, nullable=False),
        sa.Column("wordpress_post_id", sa.Integer, nullable=True),
        sa.Column("wordpress_url", sa.String(1000), nullable=True),
        sa.Column("success", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("response_snippet", sa.Text, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("gsc_submitted", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("gsc_index_status", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_publish_history_generated_article_id", "publish_history", ["generated_article_id"])


def downgrade() -> None:
    op.drop_table("publish_history")
    op.drop_table("internal_links")
    op.drop_table("keywords")
    op.drop_table("logs")
    op.drop_table("scheduled_jobs")
    op.drop_table("social_posts")
    op.drop_table("images")
    op.drop_table("generated_articles")
    op.drop_table("news_articles")

    bind = op.get_bind()
    for name in (
        "publish_action_enum", "log_level_enum", "job_status_enum", "social_status_enum",
        "social_platform_enum", "image_status_enum", "article_status_enum", "news_status_enum",
    ):
        PgEnum(name=name).drop(bind, checkfirst=True)