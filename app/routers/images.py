"""
MODULE 13: ADMIN API - /images

Lists generated images and lets an operator trigger image generation
(Module 6) for a specific article, either the full set or a single type.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import IndcadError, NotFoundError
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.enums import ImageStatus
from app.models.generated_article import GeneratedArticle
from app.models.image import Image
from app.schemas.misc import ImageListResponse, ImageRead
from app.services.image_generator import IMAGE_SPECS, ImageGenerator

router = APIRouter(prefix="/images", tags=["Images"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=ImageListResponse)
def list_images(
    generated_article_id: int | None = None,
    status: ImageStatus | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Image)
    if generated_article_id is not None:
        stmt = stmt.where(Image.generated_article_id == generated_article_id)
    if status is not None:
        stmt = stmt.where(Image.status == status)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(Image.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    )
    return ImageListResponse(total=total, items=items)


@router.post("/generate/{article_id}", response_model=list[ImageRead])
def generate_images(article_id: int, image_type: str | None = None, db: Session = Depends(get_db)):
    article = db.get(GeneratedArticle, article_id)
    if not article:
        raise NotFoundError(f"Generated article {article_id} not found")

    if image_type and image_type not in IMAGE_SPECS:
        raise IndcadError(f"Unknown image_type '{image_type}'. Valid: {list(IMAGE_SPECS.keys())}", status_code=422)

    generator = ImageGenerator(db)
    if image_type:
        return [generator.generate_single(article, image_type)]
    return generator.generate_all_for_article(article)
