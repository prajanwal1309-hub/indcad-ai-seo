"""
MODULE 13: ADMIN API - /articles

CRUD + generation entry point for generated_articles. Generation can be
triggered either from a collected news_articles row (source_title/summary/
body excerpt are pulled from the extractor automatically) or from a raw
topic string for ad-hoc content.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import IndcadError, NotFoundError
from app.core.logging_config import logger
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.enums import ArticleStatus, NewsStatus
from app.models.generated_article import GeneratedArticle
from app.models.news_article import NewsArticle
from app.schemas.article import (
    ArticleGenerateRequest,
    GeneratedArticleListResponse,
    GeneratedArticleRead,
)
from app.services.ai_content_writer import AIContentWriter
from app.services.content_extractor import ContentExtractor
from app.services.seo_schema import build_full_schema_graph

router = APIRouter(prefix="/articles", tags=["Generated Articles"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=GeneratedArticleListResponse)
def list_articles(
    status: ArticleStatus | None = None,
    category: str | None = None,
    page_type: str | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(GeneratedArticle)
    if status is not None:
        stmt = stmt.where(GeneratedArticle.status == status)
    if category is not None:
        stmt = stmt.where(GeneratedArticle.category == category)
    if page_type is not None:
        stmt = stmt.where(GeneratedArticle.page_type == page_type)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(GeneratedArticle.created_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )
    return GeneratedArticleListResponse(total=total, items=items)


@router.get("/{article_id}", response_model=GeneratedArticleRead)
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.get(GeneratedArticle, article_id)
    if not article:
        raise NotFoundError(f"Generated article {article_id} not found")
    return article


@router.post("/generate", response_model=GeneratedArticleRead)
def generate_article(payload: ArticleGenerateRequest, db: Session = Depends(get_db)):
    writer = AIContentWriter(db)

    source_title = source_summary = source_body_excerpt = None
    news_article: NewsArticle | None = None
    topic = payload.topic

    if payload.news_article_id:
        news_article = db.get(NewsArticle, payload.news_article_id)
        if not news_article:
            raise NotFoundError(f"News article {payload.news_article_id} not found")

        extractor = ContentExtractor()
        extracted = extractor.extract(news_article.url)
        news_article.status = NewsStatus.EXTRACTED if extracted.is_usable() else news_article.status
        db.flush()

        source_title = news_article.title
        source_summary = news_article.summary
        source_body_excerpt = extracted.body_text
        topic = topic or news_article.title

    if not topic:
        raise IndcadError("Either 'topic' or 'news_article_id' must be provided.", status_code=422)

    try:
        content = writer.generate_article(
            topic=topic,
            source_title=source_title,
            source_summary=source_summary,
            source_body_excerpt=source_body_excerpt,
            category=payload.category,
            target_keyword=payload.target_keyword,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error(f"[Articles] Generation failed for topic={topic!r}: {exc}")
        raise IndcadError(f"Content generation failed: {exc}", status_code=502) from exc

    article = GeneratedArticle(
        news_article_id=news_article.id if news_article else None,
        seo_title=content.seo_title,
        slug=content.slug,
        meta_description=content.meta_description,
        meta_keywords=content.meta_keywords,
        introduction=content.introduction,
        body=content.body,
        subheadings=content.subheadings,
        tables=[t.model_dump() for t in content.tables],
        lists=[l.model_dump() for l in content.lists],
        faqs=[f.model_dump() for f in content.faqs],
        conclusion=content.conclusion,
        cta=content.cta,
        json_ld_schema=content.json_ld_schema,
        image_prompt=content.image_prompt,
        instagram_caption=content.instagram_caption,
        facebook_caption=content.facebook_caption,
        linkedin_post=content.linkedin_post,
        twitter_thread=content.twitter_thread,
        pinterest_description=content.pinterest_description,
        youtube_description=content.youtube_description,
        email_newsletter_html=content.email_newsletter_html,
        category=payload.category,
        page_type=payload.page_type,
        status=ArticleStatus.READY,
    )
    db.add(article)
    db.flush()

    # Deterministic schema fields (breadcrumbs/org/website) always win over
    # whatever the model produced for json_ld_schema.
    article.json_ld_schema = build_full_schema_graph(article)

    if news_article:
        news_article.status = NewsStatus.GENERATED

    db.commit()
    db.refresh(article)
    logger.info(f"[Articles] Generated article id={article.id} slug={article.slug}")
    return article


@router.delete("/{article_id}")
def delete_article(article_id: int, db: Session = Depends(get_db)):
    article = db.get(GeneratedArticle, article_id)
    if not article:
        raise NotFoundError(f"Generated article {article_id} not found")
    db.delete(article)
    db.commit()
    return {"deleted": True, "id": article_id}
