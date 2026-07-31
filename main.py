"""
INDCAD AI SEO Automation Platform - application entrypoint.

Run locally with:
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload

Run in production (see Dockerfile / render.yaml):
    uvicorn main:app --host 0.0.0.0 --port $PORT
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config.settings import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import logger
from app.routers import all_routers
from app.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"[Startup] {settings.APP_NAME} starting in '{settings.APP_ENV}' environment.")
    start_scheduler()
    yield
    logger.info("[Shutdown] Stopping scheduler and shutting down.")
    stop_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered SEO content automation platform for INDCAD (Canadian immigration).",
    version="1.0.0",
    debug=settings.APP_DEBUG,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

for router in all_routers:
    app.include_router(router)

# Serves generated images (featured/social) directly, e.g. for previewing
# before a WordPress upload completes. Mounted last so it never shadows API routes.
app.mount("/generated-images", StaticFiles(directory="generated_images"), name="generated-images")


@app.get("/", tags=["Health"])
def root():
    return {
        "app": settings.APP_NAME,
        "status": "ok",
        "environment": settings.APP_ENV,
        "dashboard": "/dashboard",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
