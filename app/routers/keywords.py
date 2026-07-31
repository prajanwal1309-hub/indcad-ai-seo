"""
MODULE 13: ADMIN API - /keywords

Full CRUD for the `keywords` table, which drives keyword targeting for the
AI Content Writer and Programmatic SEO modules.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import IndcadError, NotFoundError
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.keyword import Keyword
from app.schemas.misc import KeywordCreate, KeywordListResponse, KeywordRead

router = APIRouter(prefix="/keywords", tags=["Keywords"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=KeywordListResponse)
def list_keywords(
    category: str | None = None,
    is_active: bool | None = None,
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Keyword)
    if category is not None:
        stmt = stmt.where(Keyword.category == category)
    if is_active is not None:
        stmt = stmt.where(Keyword.is_active == is_active)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(Keyword.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    )
    return KeywordListResponse(total=total, items=items)


@router.post("", response_model=KeywordRead)
def create_keyword(payload: KeywordCreate, db: Session = Depends(get_db)):
    existing = db.execute(select(Keyword).where(Keyword.keyword == payload.keyword)).scalar_one_or_none()
    if existing:
        raise IndcadError(f"Keyword '{payload.keyword}' already exists (id={existing.id}).", status_code=409)

    keyword = Keyword(**payload.model_dump())
    db.add(keyword)
    db.commit()
    db.refresh(keyword)
    return keyword


@router.put("/{keyword_id}", response_model=KeywordRead)
def update_keyword(keyword_id: int, payload: KeywordCreate, db: Session = Depends(get_db)):
    keyword = db.get(Keyword, keyword_id)
    if not keyword:
        raise NotFoundError(f"Keyword {keyword_id} not found")

    for field, value in payload.model_dump().items():
        setattr(keyword, field, value)

    db.commit()
    db.refresh(keyword)
    return keyword


@router.delete("/{keyword_id}")
def delete_keyword(keyword_id: int, db: Session = Depends(get_db)):
    keyword = db.get(Keyword, keyword_id)
    if not keyword:
        raise NotFoundError(f"Keyword {keyword_id} not found")
    db.delete(keyword)
    db.commit()
    return {"deleted": True, "id": keyword_id}
