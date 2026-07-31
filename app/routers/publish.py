"""
MODULE 13: ADMIN API - /publish

Publishes (or updates) a generated_articles row to WordPress, uploads any
not-yet-uploaded images first so the featured image can be attached, then
submits the resulting URL to Google Search Console. Also exposes publish
history and a delete endpoint.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import IndcadError, NotFoundError
from app.core.logging_config import logger
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.enums import ArticleStatus, ImageStatus
from app.models.generated_article import GeneratedArticle
from app.models.publish_history import PublishHistory
from app.schemas.misc import PublishHistoryRead, PublishRequest
from app.services.google_search_console import GoogleSearchConsoleClient
from app.services.wordpress_client import WordPressClient

router = APIRouter(prefix="/publish", tags=["Publish"], dependencies=[Depends(require_api_key)])


@router.get("/history", response_model=list[PublishHistoryRead])
def list_publish_history(
    generated_article_id: int | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(PublishHistory)
    if generated_article_id is not None:
        stmt = stmt.where(PublishHistory.generated_article_id == generated_article_id)
    items = (
        db.execute(stmt.order_by(PublishHistory.created_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )
    return items


@router.post("", response_model=PublishHistoryRead)
def publish_article(payload: PublishRequest, db: Session = Depends(get_db)):
    article = db.get(GeneratedArticle, payload.generated_article_id)
    if not article:
        raise NotFoundError(f"Generated article {payload.generated_article_id} not found")

    wp_client = WordPressClient(db)
    if not wp_client.is_configured():
        raise IndcadError("WordPress is not configured. Set WORDPRESS_BASE_URL/USERNAME/APP_PASSWORD.", status_code=503)

    if payload.status not in ("draft", "publish"):
        raise IndcadError("status must be 'draft' or 'publish'", status_code=422)

    for image in article.images:
        if image.status == ImageStatus.GENERATED:
            wp_client.upload_media(image)

    history = wp_client.publish_article(article, status=payload.status)

    if history.success:
        article.status = ArticleStatus.PUBLISHED if payload.status == "publish" else ArticleStatus.READY
        if payload.status == "publish" and history.wordpress_url:
            gsc = GoogleSearchConsoleClient(db)
            if gsc.is_configured():
                result = gsc.submit_url(history.wordpress_url, generated_article_id=article.id)
                history.gsc_submitted = True
                history.gsc_index_status = result.get("verdict") or result.get("error")
    else:
        article.status = ArticleStatus.FAILED
        article.error_message = history.error_message

    db.commit()
    db.refresh(history)
    logger.info(f"[Publish] article id={article.id} status={payload.status} success={history.success}")
    return history


@router.delete("/{article_id}", response_model=PublishHistoryRead)
def unpublish_article(article_id: int, force: bool = False, db: Session = Depends(get_db)):
    article = db.get(GeneratedArticle, article_id)
    if not article:
        raise NotFoundError(f"Generated article {article_id} not found")
    if not article.wordpress_post_id:
        raise IndcadError("This article has no associated WordPress post to delete.", status_code=422)

    wp_client = WordPressClient(db)
    history = wp_client.delete_post(article, force=force)

    if history.success:
        article.status = ArticleStatus.ARCHIVED
        article.wordpress_post_id = None

    db.commit()
    db.refresh(history)
    return history
