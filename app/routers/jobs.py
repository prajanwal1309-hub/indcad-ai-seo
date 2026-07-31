"""
MODULE 13: ADMIN API - /jobs

Read access to the scheduled_jobs run history, plus a manual trigger for
the full Module 12 pipeline (useful for testing outside the hourly cron).
"""
from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.database.session import get_db
from app.models.scheduled_job import ScheduledJob
from app.schemas.misc import ScheduledJobListResponse
from app.scheduler.pipeline import run_full_pipeline

router = APIRouter(prefix="/jobs", tags=["Scheduler Jobs"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=ScheduledJobListResponse)
def list_jobs(
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(ScheduledJob).order_by(ScheduledJob.created_at.desc()).limit(limit).offset(offset)
    items = db.execute(stmt).scalars().all()
    total_stmt = select(ScheduledJob)
    total = len(db.execute(total_stmt).scalars().all())
    return ScheduledJobListResponse(total=total, items=items)


@router.post("/run")
def trigger_pipeline_run(background_tasks: BackgroundTasks):
    """Runs the full Module 12 pipeline immediately, in the background."""
    background_tasks.add_task(run_full_pipeline)
    return {"triggered": True, "message": "Pipeline run started in the background."}
