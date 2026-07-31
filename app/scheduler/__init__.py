"""
MODULE 12: SCHEDULER

Exposes `start_scheduler` / `stop_scheduler` (called from main.py's
lifespan handlers) and `run_full_pipeline` (called by the scheduled job
itself, the manual /jobs/run endpoint, and tests).
"""
from app.scheduler.jobs import get_scheduler, is_scheduler_running, start_scheduler, stop_scheduler
from app.scheduler.pipeline import run_full_pipeline

__all__ = [
    "start_scheduler",
    "stop_scheduler",
    "is_scheduler_running",
    "get_scheduler",
    "run_full_pipeline",
]
