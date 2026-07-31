"""
MODULE 12: SCHEDULER (APScheduler wiring)

Starts a BackgroundScheduler that runs the full pipeline every
SCHEDULER_INTERVAL_HOURS hours (default 1), respecting SCHEDULER_ENABLED.
Called from main.py's FastAPI startup/shutdown events.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config.settings import settings
from app.core.logging_config import logger
from app.scheduler.pipeline import run_full_pipeline

_scheduler: BackgroundScheduler | None = None

PIPELINE_JOB_ID = "indcad_full_pipeline"


def start_scheduler() -> None:
    global _scheduler

    if not settings.SCHEDULER_ENABLED:
        logger.info("[Scheduler] SCHEDULER_ENABLED=False, not starting the background scheduler.")
        return

    if _scheduler is not None and _scheduler.running:
        logger.warning("[Scheduler] Scheduler already running, ignoring duplicate start request.")
        return

    _scheduler = BackgroundScheduler(timezone=settings.TIMEZONE)
    _scheduler.add_job(
        run_full_pipeline,
        trigger=IntervalTrigger(hours=settings.SCHEDULER_INTERVAL_HOURS),
        id=PIPELINE_JOB_ID,
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info(
        f"[Scheduler] Started. Full pipeline will run every {settings.SCHEDULER_INTERVAL_HOURS} hour(s)."
    )


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("[Scheduler] Stopped.")
    _scheduler = None


def is_scheduler_running() -> bool:
    return _scheduler is not None and _scheduler.running


def get_scheduler() -> BackgroundScheduler | None:
    return _scheduler
