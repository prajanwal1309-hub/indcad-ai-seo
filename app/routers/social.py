"""
MODULE 13: ADMIN API - /social

Lists persisted social_posts rows and lets an operator (re)generate the
platform posts for a given article (Module 10), plus a helper endpoint to
build an email digest (Module 11) on demand.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.enums import SocialPlatform, SocialStatus
from app.models.generated_article import GeneratedArticle
from app.models.social_post import SocialPost
from app.schemas.misc import SocialPostListResponse, SocialPostRead
from app.services.email_newsletter import EmailNewsletterService
from app.services.social_media import SocialMediaService

router = APIRouter(prefix="/social", tags=["Social Media"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=SocialPostListResponse)
def list_social_posts(
    generated_article_id: int | None = None,
    platform: SocialPlatform | None = None,
    status: SocialStatus | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(SocialPost)
    if generated_article_id is not None:
        stmt = stmt.where(SocialPost.generated_article_id == generated_article_id)
    if platform is not None:
        stmt = stmt.where(SocialPost.platform == platform)
    if status is not None:
        stmt = stmt.where(SocialPost.status == status)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(SocialPost.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    )
    return SocialPostListResponse(total=total, items=items)


@router.post("/generate/{article_id}", response_model=list[SocialPostRead])
def generate_social_posts(article_id: int, force: bool = False, db: Session = Depends(get_db)):
    article = db.get(GeneratedArticle, article_id)
    if not article:
        raise NotFoundError(f"Generated article {article_id} not found")

    service = SocialMediaService(db)
    posts = service.generate_for_article(article, force=force)
    db.commit()
    return posts


@router.get("/newsletter/digest")
def get_newsletter_digest(hours: int = 24, max_articles: int = 10, db: Session = Depends(get_db)):
    service = EmailNewsletterService(db)
    html = service.build_digest(hours=hours, max_articles=max_articles)
    return {"html": html}
