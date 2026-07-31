"""
MODULE 13: ADMIN API - /news

Exposes the collected news_articles table and lets an operator trigger the
News Collector (Module 1) on demand, either for every configured source or
for a single source by key.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config.news_sources import NEWS_SOURCES
from app.core.exceptions import NotFoundError
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.enums import NewsStatus
from app.models.news_article import NewsArticle
from app.schemas.news import NewsArticleListResponse, NewsArticleRead
from app.services.news_collector import NewsCollector

router = APIRouter(prefix="/news", tags=["News Collector"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=NewsArticleListResponse)
def list_news(
    status: NewsStatus | None = None,
    source_key: str | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(NewsArticle)
    if status is not None:
        stmt = stmt.where(NewsArticle.status == status)
    if source_key is not None:
        stmt = stmt.where(NewsArticle.source_key == source_key)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(NewsArticle.created_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )
    return NewsArticleListResponse(total=total, items=items)


@router.get("/sources")
def list_sources():
    return {"sources": NEWS_SOURCES}


@router.get("/{news_id}", response_model=NewsArticleRead)
def get_news(news_id: int, db: Session = Depends(get_db)):
    article = db.get(NewsArticle, news_id)
    if not article:
        raise NotFoundError(f"News article {news_id} not found")
    return article


@router.post("/collect")
def collect_news(source_key: str | None = None, db: Session = Depends(get_db)):
    collector = NewsCollector(db)
    if source_key:
        return collector.collect_source_by_key(source_key)
    return collector.collect_all()
