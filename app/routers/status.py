"""
MODULE 13: ADMIN API - /status

Single endpoint summarizing platform health: DB connectivity, which
external integrations are configured, the scheduler's running state, and
today's article counts by status. Backs the Dashboard (Module 14) header.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.enums import ArticleStatus
from app.models.generated_article import GeneratedArticle
from app.schemas.misc import PlatformStatus
from app.scheduler import jobs as scheduler_jobs
from app.services.google_search_console import GA4Client, GoogleSearchConsoleClient
from app.services.wordpress_client import WordPressClient

router = APIRouter(prefix="/status", tags=["Status"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=PlatformStatus)
def get_status(db: Session = Depends(get_db)):
    db_connected = True
    try:
        db.execute(select(func.now()))
    except SQLAlchemyError:
        db_connected = False

    today = datetime.now(timezone.utc).date()
    today_stmt = select(GeneratedArticle).where(func.date(GeneratedArticle.created_at) == today)
    today_articles = db.execute(today_stmt).scalars().all()

    return PlatformStatus(
        app_name=settings.APP_NAME,
        app_env=settings.APP_ENV,
        database_connected=db_connected,
        scheduler_enabled=settings.SCHEDULER_ENABLED,
        scheduler_running=scheduler_jobs.is_scheduler_running(),
        openai_configured=bool(settings.OPENAI_API_KEY),
        wordpress_configured=WordPressClient(db).is_configured(),
        gsc_configured=GoogleSearchConsoleClient(db).is_configured(),
        ga4_configured=GA4Client().is_configured(),
        articles_today=len(today_articles),
        published_today=sum(1 for a in today_articles if a.status == ArticleStatus.PUBLISHED),
        pending_today=sum(1 for a in today_articles if a.status in (ArticleStatus.DRAFT, ArticleStatus.READY)),
        failed_today=sum(1 for a in today_articles if a.status == ArticleStatus.FAILED),
    )
