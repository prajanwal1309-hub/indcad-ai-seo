"""
MODULE 12: SCHEDULER (pipeline logic)

Implements the full hourly workflow:

    Fetch News -> Extract -> Generate Content -> Generate Images ->
    Generate Schema -> Internal Linking -> Publish -> Submit to Search
    Console -> Generate Social Media -> Store Logs

Internal linking is already applied inside AIContentWriter.generate_article,
and JSON-LD schema is finalized right after the article row is created, so
this function's job is mainly to orchestrate the services in order, persist
a ScheduledJob row tracking counts, and never let one failing article stop
the rest of the batch.
"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.logging_config import logger
from app.database.session import db_session
from app.models.enums import ArticleStatus, ImageStatus, JobStatus, LogLevel, NewsStatus
from app.models.generated_article import GeneratedArticle
from app.models.log import Log
from app.models.news_article import NewsArticle
from app.models.scheduled_job import ScheduledJob
from app.services.ai_content_writer import AIContentWriter
from app.services.content_extractor import ContentExtractor
from app.services.google_search_console import GoogleSearchConsoleClient
from app.services.image_generator import ImageGenerator
from app.services.news_collector import NewsCollector
from app.services.seo_schema import build_full_schema_graph
from app.services.social_media import SocialMediaService
from app.services.wordpress_client import WordPressClient


def run_full_pipeline() -> dict:
    """Entry point called by APScheduler (and by the manual /jobs/run endpoint)."""
    with db_session() as db:
        job = ScheduledJob(job_name="full_pipeline", status=JobStatus.RUNNING, started_at=datetime.now(timezone.utc))
        db.add(job)
        db.flush()

        try:
            summary = _execute_pipeline(db, job)
            job.status = JobStatus.SUCCESS
            job.summary = str(summary)
        except Exception as exc:  # noqa: BLE001
            job.status = JobStatus.FAILED
            job.error_message = str(exc)
            logger.exception(f"[Pipeline] Full pipeline run failed: {exc}")
            summary = {"error": str(exc)}
        finally:
            job.finished_at = datetime.now(timezone.utc)
            db.add(
                Log(
                    level=LogLevel.INFO if job.status == JobStatus.SUCCESS else LogLevel.ERROR,
                    module="scheduler.pipeline",
                    message=f"Pipeline run finished with status={job.status.value}",
                    context=summary if isinstance(summary, dict) else None,
                )
            )

        return summary


def _execute_pipeline(db: Session, job: ScheduledJob) -> dict:
    summary = {"fetched": 0, "extracted": 0, "generated": 0, "published": 0, "failed": 0}

    # 1. FETCH NEWS
    collect_summary = NewsCollector(db).collect_all()
    summary["fetched"] = collect_summary.get("new", 0)
    job.articles_fetched = summary["fetched"]

    # Pull the batch of NEW articles to process this run (capped so a single
    # run can't blow through the whole OpenAI/WordPress rate budget).
    pending = (
        db.execute(
            select(NewsArticle)
            .where(NewsArticle.status == NewsStatus.NEW)
            .order_by(NewsArticle.created_at.asc())
            .limit(settings.SCHEDULER_MAX_ARTICLES_PER_RUN)
        )
        .scalars()
        .all()
    )

    extractor = ContentExtractor()
    writer = AIContentWriter(db)
    image_generator = ImageGenerator(db)
    social_service = SocialMediaService(db)
    wp_client = WordPressClient(db)
    gsc_client = GoogleSearchConsoleClient(db)

    for news_article in pending:
        try:
            # 2. EXTRACT
            extracted = extractor.extract(news_article.url)
            if not extracted.is_usable():
                news_article.status = NewsStatus.SKIPPED
                news_article.error_message = "Extraction produced insufficient content."
                db.flush()
                continue

            news_article.status = NewsStatus.EXTRACTED
            db.flush()
            summary["extracted"] += 1

            # 3. GENERATE CONTENT (internal linking is applied inside the writer)
            content = writer.generate_article(
                topic=news_article.title,
                source_title=news_article.title,
                source_summary=news_article.summary,
                source_body_excerpt=extracted.body_text,
                category=news_article.category,
            )

            article = GeneratedArticle(
                news_article_id=news_article.id,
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
                category=news_article.category,
                page_type="news",
                status=ArticleStatus.DRAFT,
            )
            db.add(article)
            db.flush()

            # 4. GENERATE IMAGES
            image_generator.generate_all_for_article(article)

            # 5. GENERATE SCHEMA (deterministic parts override the model's draft)
            article.json_ld_schema = build_full_schema_graph(article)
            db.flush()

            news_article.status = NewsStatus.GENERATED
            article.status = ArticleStatus.READY
            summary["generated"] += 1

            # 6. PUBLISH (draft by default; flip WORDPRESS_DEFAULT_STATUS to
            # "publish" once the pipeline output has been reviewed/trusted)
            if wp_client.is_configured():
                for image in article.images:
                    if image.status == ImageStatus.GENERATED:
                        wp_client.upload_media(image)

                history = wp_client.publish_article(article, status=settings.WORDPRESS_DEFAULT_STATUS)

                if history.success:
                    article.status = (
                        ArticleStatus.PUBLISHED
                        if settings.WORDPRESS_DEFAULT_STATUS == "publish"
                        else ArticleStatus.READY
                    )
                    news_article.status = NewsStatus.PUBLISHED
                    summary["published"] += 1

                    # 7. SUBMIT TO SEARCH CONSOLE
                    if history.wordpress_url and gsc_client.is_configured():
                        gsc_result = gsc_client.submit_url(history.wordpress_url, generated_article_id=article.id)
                        history.gsc_submitted = True
                        history.gsc_index_status = gsc_result.get("verdict") or gsc_result.get("error")
                else:
                    article.status = ArticleStatus.FAILED
                    article.error_message = history.error_message

            # 8. GENERATE SOCIAL MEDIA
            social_service.generate_for_article(article)

            db.commit()
        except Exception as exc:  # noqa: BLE001
            db.rollback()
            summary["failed"] += 1
            news_article.status = NewsStatus.FAILED
            news_article.error_message = str(exc)
            db.add(
                Log(
                    level=LogLevel.ERROR,
                    module="scheduler.pipeline",
                    message=f"Failed processing news_article id={news_article.id}: {exc}",
                )
            )
            db.commit()
            logger.error(f"[Pipeline] Failed processing news_article id={news_article.id}: {exc}")

    job.articles_generated = summary["generated"]
    job.articles_published = summary["published"]
    job.articles_failed = summary["failed"]
    db.commit()

    return summary
