"""
MODULE 3: AI CONTENT WRITER

Turns a topic (either derived from a collected news_articles row + its
extracted content, or a raw programmatic-SEO topic) into a fully structured
GeneratedArticleContent: SEO title, slug, meta description, body, FAQs,
tables, lists, JSON-LD schema, social captions for every platform, and an
image prompt - via a single structured OpenAI call, then applies internal
linking to the body before returning.

Guarantees originality by instructing the model to never copy source
wording and by only ever passing short excerpts of source material.
"""
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.logging_config import logger
from app.prompts.content_writer_prompts import CONTENT_WRITER_SYSTEM_PROMPT, build_user_prompt
from app.schemas.article import GeneratedArticleContent
from app.services.internal_linking import InternalLinkingEngine
from app.services.openai_client import generate_json
from app.utils.text_utils import slugify


class AIContentWriter:
    def __init__(self, db: Session | None = None):
        self.db = db
        self.linking_engine = InternalLinkingEngine(db)

    def generate_article(
        self,
        topic: str,
        source_title: str | None = None,
        source_summary: str | None = None,
        source_body_excerpt: str | None = None,
        category: str | None = None,
        target_keyword: str | None = None,
        apply_internal_links: bool = True,
    ) -> GeneratedArticleContent:
        user_prompt = build_user_prompt(
            topic=topic,
            source_title=source_title,
            source_summary=source_summary,
            source_body_excerpt=source_body_excerpt,
            category=category,
            target_keyword=target_keyword,
        )

        raw = generate_json(system_prompt=CONTENT_WRITER_SYSTEM_PROMPT, user_prompt=user_prompt)

        try:
            content = GeneratedArticleContent.model_validate(raw)
        except ValidationError as exc:
            logger.error(f"[AIContentWriter] Model output failed schema validation: {exc}")
            content = self._coerce_content(raw, topic)

        # Ensure slug is always URL-safe regardless of what the model returned.
        content.slug = slugify(content.slug or content.seo_title or topic)

        if apply_internal_links:
            linked_body, stats = self.linking_engine.apply_links(content.body)
            content.body = linked_body
            if stats:
                logger.info(f"[AIContentWriter] Internal links applied: {stats}")

        return content

    @staticmethod
    def _coerce_content(raw: dict, topic: str) -> GeneratedArticleContent:
        """
        Best-effort recovery when the model's JSON is missing required fields -
        fills gaps with safe defaults rather than failing the whole pipeline run.
        """
        defaults = {
            "seo_title": raw.get("seo_title") or topic[:60],
            "slug": raw.get("slug") or topic,
            "meta_description": raw.get("meta_description") or f"Learn about {topic} on INDCAD.",
            "meta_keywords": raw.get("meta_keywords"),
            "introduction": raw.get("introduction") or "",
            "body": raw.get("body") or "",
            "subheadings": raw.get("subheadings") or [],
            "tables": raw.get("tables") or [],
            "lists": raw.get("lists") or [],
            "faqs": raw.get("faqs") or [],
            "conclusion": raw.get("conclusion"),
            "cta": raw.get("cta"),
            "json_ld_schema": raw.get("json_ld_schema"),
            "image_prompt": raw.get("image_prompt") or f"Editorial illustration representing {topic}",
            "instagram_caption": raw.get("instagram_caption"),
            "facebook_caption": raw.get("facebook_caption"),
            "linkedin_post": raw.get("linkedin_post"),
            "twitter_thread": raw.get("twitter_thread") or [],
            "pinterest_description": raw.get("pinterest_description"),
            "youtube_description": raw.get("youtube_description"),
            "email_newsletter_html": raw.get("email_newsletter_html"),
        }
        return GeneratedArticleContent.model_validate(defaults)
