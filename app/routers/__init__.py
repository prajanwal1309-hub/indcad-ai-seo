"""
Aggregates every router so main.py can do a single
`for router in all_routers: app.include_router(router)`.
"""
from app.routers.articles import router as articles_router
from app.routers.dashboard import router as dashboard_router
from app.routers.images import router as images_router
from app.routers.internal_links import router as internal_links_router
from app.routers.jobs import router as jobs_router
from app.routers.keywords import router as keywords_router
from app.routers.logs import router as logs_router
from app.routers.news import router as news_router
from app.routers.programmatic_seo import router as programmatic_seo_router
from app.routers.publish import router as publish_router
from app.routers.social import router as social_router
from app.routers.status import router as status_router

all_routers = [
    news_router,
    articles_router,
    images_router,
    social_router,
    logs_router,
    publish_router,
    keywords_router,
    internal_links_router,
    status_router,
    programmatic_seo_router,
    jobs_router,
    dashboard_router,
]

__all__ = ["all_routers"]
