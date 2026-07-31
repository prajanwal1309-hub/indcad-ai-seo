"""
MODULE 7: WORDPRESS

Thin, complete client around the WordPress REST API (wp/v2) using
Application Passwords for auth (Basic Auth over HTTPS). Handles posts and
media uploads, and is called by the Scheduler after content + images +
schema + internal linking are ready.
"""
from pathlib import Path

from requests.auth import HTTPBasicAuth
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.logging_config import logger
from app.models.enums import ImageStatus, PublishAction
from app.models.generated_article import GeneratedArticle
from app.models.image import Image
from app.models.publish_history import PublishHistory
from app.utils.http_client import http_delete, http_get, http_post


class WordPressClient:
    def __init__(self, db: Session):
        self.db = db
        self.base_url = settings.WORDPRESS_BASE_URL.rstrip("/")
        self.auth = HTTPBasicAuth(settings.WORDPRESS_USERNAME, settings.WORDPRESS_APP_PASSWORD)

    def is_configured(self) -> bool:
        return bool(self.base_url and settings.WORDPRESS_USERNAME and settings.WORDPRESS_APP_PASSWORD)

    # ------------------------------------------------------------------
    # MEDIA
    # ------------------------------------------------------------------
    def upload_media(self, image: Image) -> Image:
        if not image.local_path or not Path(image.local_path).exists():
            image.status = ImageStatus.FAILED
            image.error_message = "Local image file not found; cannot upload."
            self.db.flush()
            return image

        file_path = Path(image.local_path)
        try:
            with open(file_path, "rb") as f:
                file_bytes = f.read()

            resp = self._upload_media_raw(file_path, file_bytes, image.alt_text)

            data = resp.json()
            image.wordpress_media_id = data.get("id")
            image.wordpress_media_url = data.get("source_url")
            image.status = ImageStatus.UPLOADED

            if image.alt_text:
                self._patch_media_alt_text(data.get("id"), image.alt_text)

            logger.info(f"[WordPress] Uploaded media id={image.wordpress_media_id} for image id={image.id}")
        except Exception as exc:  # noqa: BLE001
            image.status = ImageStatus.FAILED
            image.error_message = str(exc)
            logger.error(f"[WordPress] Media upload failed for image id={image.id}: {exc}")

        self.db.flush()
        return image

    def _upload_media_raw(self, file_path: Path, file_bytes: bytes, alt_text: str | None):
        import requests

        headers = {
            "Content-Disposition": f'attachment; filename="{file_path.name}"',
            "Content-Type": "image/png",
        }
        resp = requests.post(
            f"{self.base_url}/wp-json/wp/v2/media",
            data=file_bytes,
            headers=headers,
            auth=self.auth,
            timeout=settings.WORDPRESS_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        return resp

    def _patch_media_alt_text(self, media_id: int | None, alt_text: str) -> None:
        if not media_id:
            return
        try:
            http_post(
                f"{self.base_url}/wp-json/wp/v2/media/{media_id}",
                json_body={"alt_text": alt_text},
                auth=(settings.WORDPRESS_USERNAME, settings.WORDPRESS_APP_PASSWORD),
                timeout=settings.WORDPRESS_TIMEOUT_SECONDS,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[WordPress] Failed to set alt text for media {media_id}: {exc}")

    # ------------------------------------------------------------------
    # POSTS
    # ------------------------------------------------------------------
    def publish_article(self, article: GeneratedArticle, status: str = "draft") -> PublishHistory:
        """
        Creates a new WP post if article.wordpress_post_id is not set,
        otherwise updates the existing post. `status` should be "draft" or
        "publish" (matches WordPress' own post status values).
        """
        featured_media_id = self._get_featured_media_id(article)
        content_html = self._render_content_html(article)

        payload = {
            "title": article.seo_title,
            "slug": article.slug,
            "content": content_html,
            "status": status,
            "excerpt": article.meta_description,
            "categories": [settings.WORDPRESS_DEFAULT_CATEGORY_ID],
        }
        if featured_media_id:
            payload["featured_media"] = featured_media_id

        # RankMath-compatible meta fields (RankMath reads these post-meta keys
        # when the RankMath REST meta fields are exposed on the site).
        payload["meta"] = {
            "rank_math_title": article.seo_title,
            "rank_math_description": article.meta_description,
            "rank_math_focus_keyword": (article.meta_keywords or "").split(",")[0].strip()
            if article.meta_keywords
            else "",
        }

        action = PublishAction.UPDATE if article.wordpress_post_id else PublishAction.CREATE
        try:
            if article.wordpress_post_id:
                resp = http_post(
                    f"{self.base_url}/wp-json/wp/v2/posts/{article.wordpress_post_id}",
                    json_body=payload,
                    auth=(settings.WORDPRESS_USERNAME, settings.WORDPRESS_APP_PASSWORD),
                    timeout=settings.WORDPRESS_TIMEOUT_SECONDS,
                )
            else:
                resp = http_post(
                    f"{self.base_url}/wp-json/wp/v2/posts",
                    json_body=payload,
                    auth=(settings.WORDPRESS_USERNAME, settings.WORDPRESS_APP_PASSWORD),
                    timeout=settings.WORDPRESS_TIMEOUT_SECONDS,
                )

            data = resp.json()
            article.wordpress_post_id = data.get("id")

            history = PublishHistory(
                generated_article_id=article.id,
                action=action,
                wordpress_post_id=data.get("id"),
                wordpress_url=data.get("link"),
                success=True,
                response_snippet=str(data.get("id")),
            )
            logger.info(f"[WordPress] {action.value} post id={data.get('id')} slug={article.slug} status={status}")
        except Exception as exc:  # noqa: BLE001
            history = PublishHistory(
                generated_article_id=article.id,
                action=action,
                success=False,
                error_message=str(exc),
            )
            logger.error(f"[WordPress] Publish failed for slug={article.slug}: {exc}")

        self.db.add(history)
        self.db.flush()
        return history

    def delete_post(self, article: GeneratedArticle, force: bool = False) -> PublishHistory:
        try:
            resp = http_delete(
                f"{self.base_url}/wp-json/wp/v2/posts/{article.wordpress_post_id}",
                params={"force": "true"} if force else None,
                auth=(settings.WORDPRESS_USERNAME, settings.WORDPRESS_APP_PASSWORD),
                timeout=settings.WORDPRESS_TIMEOUT_SECONDS,
            )
            data = resp.json()
            history = PublishHistory(
                generated_article_id=article.id,
                action=PublishAction.DELETE,
                wordpress_post_id=article.wordpress_post_id,
                success=True,
                response_snippet=str(data)[:500],
            )
        except Exception as exc:  # noqa: BLE001
            history = PublishHistory(
                generated_article_id=article.id,
                action=PublishAction.DELETE,
                wordpress_post_id=article.wordpress_post_id,
                success=False,
                error_message=str(exc),
            )
            logger.error(f"[WordPress] Delete failed for post id={article.wordpress_post_id}: {exc}")

        self.db.add(history)
        self.db.flush()
        return history

    def get_post(self, wordpress_post_id: int) -> dict | None:
        try:
            resp = http_get(
                f"{self.base_url}/wp-json/wp/v2/posts/{wordpress_post_id}",
                timeout=settings.WORDPRESS_TIMEOUT_SECONDS,
            )
            return resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.error(f"[WordPress] Failed to fetch post id={wordpress_post_id}: {exc}")
            return None

    # ------------------------------------------------------------------
    def _get_featured_media_id(self, article: GeneratedArticle) -> int | None:
        for image in article.images:
            if image.image_type == "featured" and image.wordpress_media_id:
                return image.wordpress_media_id
        return None

    def _render_content_html(self, article: GeneratedArticle) -> str:
        """
        Assembles the final WordPress post_content HTML from structured fields.

        Previously this just dumped `article.body` as one unbroken block and
        never used `article.subheadings` at all, which is why posts rendered
        as a wall of text with no real structure. This version:
          - interleaves the generated subheadings back into the body text
          - adds a jump-link table of contents
          - wraps the CTA in a styled callout box
          - renders FAQs as native collapsible <details> elements
          - ships a small scoped <style> block so the post looks intentional
            regardless of what the active theme does with plain <p>/<h2> tags
        """
        parts: list[str] = ['<div class="indcad-article">', self._article_css()]

        if article.introduction:
            parts.append(f'<p class="indcad-lead">{article.introduction}</p>')

        subheadings = list(article.subheadings or [])
        if subheadings:
            toc_items = "".join(
                f'<li><a href="#indcad-h-{i}">{h}</a></li>' for i, h in enumerate(subheadings)
            )
            parts.append(f'<nav class="indcad-toc"><strong>In this article</strong><ul>{toc_items}</ul></nav>')

        parts.append(self._render_body_with_subheadings(article.body, subheadings))

        for table in article.tables or []:
            parts.append(self._render_table_html(table))

        for lst in article.lists or []:
            parts.append(self._render_list_html(lst))

        if article.faqs:
            faq_items = "".join(
                f'<details class="indcad-faq"><summary>{faq.get("question", "")}</summary>'
                f'<p>{faq.get("answer", "")}</p></details>'
                for faq in article.faqs
            )
            parts.append(f'<h2>Frequently Asked Questions</h2><div class="indcad-faq-list">{faq_items}</div>')

        if article.conclusion:
            parts.append(f"<h2>Conclusion</h2><p>{article.conclusion}</p>")

        if article.cta:
            parts.append(f'<div class="indcad-cta"><p>{article.cta}</p></div>')

        if article.json_ld_schema:
            import json

            parts.append(
                f'<script type="application/ld+json">{json.dumps(article.json_ld_schema)}</script>'
            )

        parts.append("</div>")
        return "\n\n".join(p for p in parts if p)

    @staticmethod
    def _render_body_with_subheadings(body: str, subheadings: list[str]) -> str:
        """
        Splits the AI-generated body into paragraphs and distributes the
        generated subheadings evenly across them, so the article actually
        has visible <h2> structure instead of one flat block of text.
        """
        paragraphs = [p.strip() for p in (body or "").split("\n\n") if p.strip()]
        if not paragraphs:
            return f"<p>{body}</p>" if body else ""
        if not subheadings:
            return "\n".join(f"<p>{p}</p>" for p in paragraphs)

        # Evenly space subheadings across the available paragraphs.
        chunk_size = max(1, len(paragraphs) // len(subheadings))
        out: list[str] = []
        heading_idx = 0
        for i, para in enumerate(paragraphs):
            if heading_idx < len(subheadings) and i % chunk_size == 0 and i != 0:
                out.append(f'<h2 id="indcad-h-{heading_idx}">{subheadings[heading_idx]}</h2>')
                heading_idx += 1
            out.append(f"<p>{para}</p>")
        # Any leftover subheadings (short bodies) still get inserted at the end.
        while heading_idx < len(subheadings):
            out.append(f'<h2 id="indcad-h-{heading_idx}">{subheadings[heading_idx]}</h2>')
            heading_idx += 1
        return "\n".join(out)

    @staticmethod
    def _article_css() -> str:
        """
        Scoped "Dark Modern" styling - teal accent on a dark surface, designed
        to sit naturally against the site's existing dark hero background
        rather than fighting it with a default light-theme block.
        """
        return """<style>
.indcad-article { font-size: 1.05rem; line-height: 1.75; color: #eef6f1; }
.indcad-article .indcad-lead { font-size: 1.2rem; color: #9fe1cb; }
.indcad-article h2 { color: #eef6f1; margin-top: 2.2em; padding-top: 0.5em; border-top: 1px solid #324139; }
.indcad-article h3 { color: #9fe1cb; }
.indcad-article p { color: #d7e7df; }
.indcad-article a { color: #5dcaa5; }
.indcad-article .indcad-toc { border: 1px solid #324139; border-radius: 8px; padding: 1em 1.4em; margin: 1.5em 0; background: rgba(15,110,86,0.12); }
.indcad-article .indcad-toc strong { color: #eef6f1; }
.indcad-article .indcad-toc ul { margin: 0.5em 0 0; padding-left: 1.2em; }
.indcad-article .indcad-toc a { color: #5dcaa5; text-decoration: none; }
.indcad-article table { width: 100%; border-collapse: collapse; margin: 1.5em 0; }
.indcad-article table th, .indcad-article table td { border: 1px solid #324139; padding: 0.6em 0.8em; text-align: left; color: #d7e7df; }
.indcad-article table th { background: rgba(15,110,86,0.18); color: #eef6f1; }
.indcad-article .indcad-faq { border: 1px solid #324139; border-radius: 6px; padding: 0.8em 1em; margin-bottom: 0.6em; background: rgba(35,48,41,0.5); }
.indcad-article .indcad-faq summary { cursor: pointer; font-weight: 600; color: #eef6f1; }
.indcad-article .indcad-faq p { margin: 0.6em 0 0; }
.indcad-article .indcad-cta { border-left: 3px solid #5dcaa5; background: rgba(15,110,86,0.15); color: #eef6f1; padding: 1em 1.4em; border-radius: 0 6px 6px 0; margin: 2em 0; font-weight: 600; }
</style>"""

    @staticmethod
    def _render_table_html(table: dict) -> str:
        headers = table.get("headers", [])
        rows = table.get("rows", [])
        html = [f"<h3>{table.get('title', '')}</h3>", "<table><thead><tr>"]
        html += [f"<th>{h}</th>" for h in headers]
        html.append("</tr></thead><tbody>")
        for row in rows:
            html.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>")
        html.append("</tbody></table>")
        return "".join(html)

    @staticmethod
    def _render_list_html(lst: dict) -> str:
        items = "".join(f"<li>{item}</li>" for item in lst.get("items", []))
        return f"<h3>{lst.get('title', '')}</h3><ul>{items}</ul>"