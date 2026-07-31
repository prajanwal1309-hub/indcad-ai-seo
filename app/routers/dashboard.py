"""
MODULE 14: DASHBOARD

Serves a server-rendered HTML dashboard (app/templates/dashboard.html)
showing today's articles by status, recent logs, recent jobs, and a live
snapshot of Search Console / GA4 traffic when configured. The template
itself fetches everything client-side from the Admin API endpoints (Module
13) using fetch(), so this route just needs to render the shell page and
pass through the admin API key for the browser to use.
"""
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from app.config.settings import settings

router = APIRouter(tags=["Dashboard"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/dashboard")
def dashboard(request: Request):
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "app_name": settings.APP_NAME,
            "app_env": settings.APP_ENV,
        },
    )
