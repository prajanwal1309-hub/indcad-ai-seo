"""
MODULE 10: SOCIAL MEDIA

The AI Content Writer (Module 3) already generates copy for every platform
as part of the single structured call. This service is responsible for
turning that copy into persisted `social_posts` rows - one per platform -
so they can be queued, tracked, and (optionally) pushed out by an external
scheduler/automation, and so the Admin API / Dashboard can list them.
"""
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.logging_config import logger
from app.models.enums import SocialPlatform, SocialStatus
from app.models.generated_article import GeneratedArticle
from app.models.social_post import SocialPost

# Maps platform -> (article field holding the copy, whether the field is a list of posts)
PLATFORM_FIELD_MAP: dict[SocialPlatform, tuple[str, bool]] = {
    SocialPlatform.INSTAGRAM: ("instagram_caption", False),
    SocialPlatform.FACEBOOK: ("facebook_caption", False),
    SocialPlatform.LINKEDIN: ("linkedin_post", False),
    SocialPlatform.TWITTER: ("twitter_thread", True),
    SocialPlatform.PINTEREST: ("pinterest_description", False),
    SocialPlatform.YOUTUBE: ("youtube_description", False),
    SocialPlatform.EMAIL: ("email_newsletter_html", False),
}

# Platforms gated by an explicit enable flag in settings; Threads has no
# dedicated caption field yet, so it always reuses the Twitter/X thread copy.
PLATFORM_ENABLED_MAP = {
    SocialPlatform.INSTAGRAM: settings.INSTAGRAM_ENABLED,
    SocialPlatform.FACEBOOK: settings.FACEBOOK_ENABLED,
    SocialPlatform.LINKEDIN: settings.LINKEDIN_ENABLED,
    SocialPlatform.TWITTER: settings.TWITTER_ENABLED,
    SocialPlatform.PINTEREST: settings.PINTEREST_ENABLED,
}


class SocialMediaService:
    def __init__(self, db: Session):
        self.db = db

    def generate_for_article(self, article: GeneratedArticle, force: bool = False) -> list[SocialPost]:
        """
        Creates one SocialPost row per platform that has content available.
        Platform enable flags gate Instagram/Facebook/LinkedIn/Twitter/Pinterest
        (so a client without those accounts connected yet doesn't accumulate
        noise); YouTube description and the Email newsletter are always stored
        since they double as on-site/CRM copy regardless of social config.
        """
        created: list[SocialPost] = []

        for platform, (field_name, is_list) in PLATFORM_FIELD_MAP.items():
            gate = PLATFORM_ENABLED_MAP.get(platform)
            if gate is False and not force:
                continue

            value = getattr(article, field_name, None)
            if not value:
                continue

            content = self._format_content(value, is_list)
            if not content:
                continue

            existing = next(
                (p for p in article.social_posts if p.platform == platform),
                None,
            )
            if existing and not force:
                continue

            post = existing or SocialPost(generated_article_id=article.id, platform=platform)
            post.content = content
            post.status = SocialStatus.DRAFT
            self.db.add(post)
            created.append(post)

        self.db.flush()
        logger.info(
            f"[SocialMedia] Prepared {len(created)} social post(s) for article slug={article.slug}"
        )
        return created

    @staticmethod
    def _format_content(value, is_list: bool) -> str:
        if is_list:
            items = [str(v).strip() for v in value if str(v).strip()]
            return "\n\n".join(f"{i + 1}/{len(items)} {tweet}" for i, tweet in enumerate(items))
        return str(value).strip()
