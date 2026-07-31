"""
MODULE 13: ADMIN API - /logs

Read-only access to platform logs stored in the `logs` table (Loguru is the
runtime logging sink; this table stores structured, queryable pipeline
events written explicitly by the scheduler/services alongside it).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.database.session import get_db
from app.models.enums import LogLevel
from app.models.log import Log
from app.schemas.misc import LogListResponse

router = APIRouter(prefix="/logs", tags=["Logs"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=LogListResponse)
def list_logs(
    level: LogLevel | None = None,
    module: str | None = None,
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Log)
    if level is not None:
        stmt = stmt.where(Log.level == level)
    if module is not None:
        stmt = stmt.where(Log.module == module)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(Log.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    )
    return LogListResponse(total=total, items=items)
