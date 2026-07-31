"""
MODULE 13: ADMIN API - /internal-links

Full CRUD for the `internal_links` table (Module 5's configurable DB-backed
keyword -> URL map). When this table has active rows, the Internal Linking
Engine prefers it over app/config/internal_links.json.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.internal_link import InternalLink
from app.schemas.misc import InternalLinkCreate, InternalLinkListResponse, InternalLinkRead

router = APIRouter(prefix="/internal-links", tags=["Internal Linking"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=InternalLinkListResponse)
def list_internal_links(
    is_active: bool | None = None,
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(InternalLink)
    if is_active is not None:
        stmt = stmt.where(InternalLink.is_active == is_active)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(InternalLink.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    )
    return InternalLinkListResponse(total=total, items=items)


@router.post("", response_model=InternalLinkRead)
def create_internal_link(payload: InternalLinkCreate, db: Session = Depends(get_db)):
    link = InternalLink(**payload.model_dump())
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@router.put("/{link_id}", response_model=InternalLinkRead)
def update_internal_link(link_id: int, payload: InternalLinkCreate, db: Session = Depends(get_db)):
    link = db.get(InternalLink, link_id)
    if not link:
        raise NotFoundError(f"Internal link {link_id} not found")

    for field, value in payload.model_dump().items():
        setattr(link, field, value)

    db.commit()
    db.refresh(link)
    return link


@router.delete("/{link_id}")
def delete_internal_link(link_id: int, db: Session = Depends(get_db)):
    link = db.get(InternalLink, link_id)
    if not link:
        raise NotFoundError(f"Internal link {link_id} not found")
    db.delete(link)
    db.commit()
    return {"deleted": True, "id": link_id}
