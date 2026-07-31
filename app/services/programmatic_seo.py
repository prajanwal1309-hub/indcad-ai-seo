"""
MODULE 4: PROGRAMMATIC SEO

Iterates over every page spec defined in app.config.programmatic_seo_config,
skips specs whose slug already exists as a generated_articles row (so re-runs
are idempotent and cheap), and calls the AI Content Writer to produce full
content for each new page, storing the result with page_type/category set
so the Dashboard and WordPress publisher can filter by them.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.programmatic_seo_config import PAGE_TYPE_BUILDERS, PageSpec, build_all_pages
from app.core.logging_config import logger
from app.models.enums import ArticleStatus
from app.models.generated_article import GeneratedArticle
from app.services.ai_content_writer import AIContentWriter
from app.utils.text_utils import slugify


class ProgrammaticSEOGenerator:
    def __init__(self, db: Session):
        self.db = db
        self.writer = AIContentWriter(db)

    def generate_page_type(self, page_type_key: str, limit: int | None = None) -> dict:
        builder = PAGE_TYPE_BUILDERS.get(page_type_key)
        if builder is None:
            raise ValueError(
                f"Unknown page type '{page_type_key}'. Valid options: {list(PAGE_TYPE_BUILDERS.keys())}"
            )
        specs = builder()
        if limit:
            specs = specs[:limit]
        return self._generate_specs(specs)

    def generate_all(self, limit_per_type: int | None = None) -> dict:
        overall = {"created": 0, "skipped": 0, "failed": 0, "by_page_type": {}}
        for page_type_key in PAGE_TYPE_BUILDERS:
            result = self.generate_page_type(page_type_key, limit=limit_per_type)
            overall["created"] += result["created"]
            overall["skipped"] += result["skipped"]
            overall["failed"] += result["failed"]
            overall["by_page_type"][page_type_key] = result
        return overall

    # ------------------------------------------------------------------
    def _generate_specs(self, specs: list[PageSpec]) -> dict:
        result = {"created": 0, "skipped": 0, "failed": 0}

        for spec in specs:
            slug = slugify(spec["slug"])
            existing = self.db.execute(
                select(GeneratedArticle.id).where(GeneratedArticle.slug == slug)
            ).first()
            if existing:
                result["skipped"] += 1
                continue

            try:
                content = self.writer.generate_article(
                    topic=spec["topic"],
                    category=spec["category"],
                    target_keyword=spec["target_keyword"],
                )
                content.slug = slug  # enforce the deterministic programmatic slug

                article = GeneratedArticle(
                    seo_title=content.seo_title,
                    slug=content.slug,
                    meta_description=content.meta_description,
                    meta_keywords=content.meta_keywords,
                    introduction=content.introduction,
                    body=content.body,
                    subheadings=content.subheadings,
                    tables=[t.model_dump() for t in content.tables],
                    lists=[l.model_dump() for l in content.lists],
                    faqs=[f.model_dump() for f in content.faqs],
                    conclusion=content.conclusion,
                    cta=content.cta,
                    json_ld_schema=content.json_ld_schema,
                    image_prompt=content.image_prompt,
                    instagram_caption=content.instagram_caption,
                    facebook_caption=content.facebook_caption,
                    linkedin_post=content.linkedin_post,
                    twitter_thread=content.twitter_thread,
                    pinterest_description=content.pinterest_description,
                    youtube_description=content.youtube_description,
                    email_newsletter_html=content.email_newsletter_html,
                    category=spec["category"],
                    page_type=spec["page_type"],
                    status=ArticleStatus.READY,
                )
                self.db.add(article)
                self.db.flush()
                result["created"] += 1
                logger.info(f"[ProgrammaticSEO] Created page slug={slug} page_type={spec['page_type']}")
            except Exception as exc:  # noqa: BLE001
                result["failed"] += 1
                logger.error(f"[ProgrammaticSEO] Failed to generate slug={slug}: {exc}")

        self.db.commit()
        return result

    def total_planned_pages(self) -> int:
        return len(build_all_pages())
