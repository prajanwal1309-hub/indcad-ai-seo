"""
Import every ORM model here so that:
  1. `Base.metadata` is fully populated for Alembic autogenerate / create_all.
  2. Relationship string references (e.g. "GeneratedArticle") resolve correctly.
"""
from app.database.session import Base  # noqa: F401
from app.models.news_article import NewsArticle  # noqa: F401
from app.models.generated_article import GeneratedArticle  # noqa: F401
from app.models.image import Image  # noqa: F401
from app.models.social_post import SocialPost  # noqa: F401
from app.models.scheduled_job import ScheduledJob  # noqa: F401
from app.models.log import Log  # noqa: F401
from app.models.keyword import Keyword  # noqa: F401
from app.models.internal_link import InternalLink  # noqa: F401
from app.models.publish_history import PublishHistory  # noqa: F401

__all__ = [
    "Base",
    "NewsArticle",
    "GeneratedArticle",
    "Image",
    "SocialPost",
    "ScheduledJob",
    "Log",
    "Keyword",
    "InternalLink",
    "PublishHistory",
]
