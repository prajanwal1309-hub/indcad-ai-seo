"""
MODULE 11: EMAIL

Two responsibilities:
1. Persist the per-article newsletter snippet the AI Content Writer already
   generates (`email_newsletter_html`) as an `email` SocialPost row - handled
   by SocialMediaService, so a single article's email blurb is queryable
   alongside its other social copy.
2. Build a combined daily/weekly digest HTML newsletter out of several
   recently generated articles, for cases where INDCAD wants to send one
   roundup email rather than one email per article.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.models.enums import ArticleStatus
from app.models.generated_article import GeneratedArticle


class EmailNewsletterService:
    def __init__(self, db: Session):
        self.db = db

    def build_digest(self, hours: int = 24, max_articles: int = 10) -> str:
        """Builds a single HTML newsletter summarizing recently generated/published articles."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

        articles = (
            self.db.execute(
                select(GeneratedArticle)
                .where(GeneratedArticle.created_at >= cutoff)
                .where(GeneratedArticle.status.in_([ArticleStatus.READY, ArticleStatus.PUBLISHED]))
                .order_by(GeneratedArticle.created_at.desc())
                .limit(max_articles)
            )
            .scalars()
            .all()
        )

        return self._render_digest_html(articles)

    @staticmethod
    def _render_digest_html(articles: list[GeneratedArticle]) -> str:
        base = settings.SITE_BASE_URL.rstrip("/")
        cards = []
        for article in articles:
            url = f"{base}/{article.slug}"
            cards.append(
                f"""
                <tr>
                  <td style="padding:16px 0;border-bottom:1px solid #e5e7eb;">
                    <h2 style="margin:0 0 8px;font-size:18px;color:#111827;">
                      <a href="{url}" style="color:#111827;text-decoration:none;">{article.seo_title}</a>
                    </h2>
                    <p style="margin:0 0 12px;color:#4b5563;font-size:14px;line-height:1.5;">
                      {article.meta_description}
                    </p>
                    <a href="{url}" style="display:inline-block;padding:8px 16px;background:#1d4ed8;
                       color:#ffffff;text-decoration:none;border-radius:6px;font-size:13px;">
                      Read the full article
                    </a>
                  </td>
                </tr>
                """
            )

        if not cards:
            cards.append(
                "<tr><td style='padding:24px 0;color:#6b7280;'>No new articles in this period.</td></tr>"
            )

        return f"""
        <html>
          <body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,Helvetica,sans-serif;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;">
              <tr>
                <td align="center" style="padding:24px 0;">
                  <table role="presentation" width="600" cellpadding="0" cellspacing="0"
                         style="background:#ffffff;border-radius:8px;overflow:hidden;">
                    <tr>
                      <td style="padding:24px;background:#111827;">
                        <h1 style="margin:0;color:#ffffff;font-size:20px;">INDCAD Immigration Update</h1>
                      </td>
                    </tr>
                    <tr>
                      <td style="padding:0 24px;">
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
                          {''.join(cards)}
                        </table>
                      </td>
                    </tr>
                    <tr>
                      <td style="padding:16px 24px;color:#9ca3af;font-size:12px;">
                        You are receiving this because you subscribed to INDCAD immigration updates.
                        <a href="{base}/unsubscribe" style="color:#9ca3af;">Unsubscribe</a>
                      </td>
                    </tr>
                  </table>
                </td>
              </tr>
            </table>
          </body>
        </html>
        """
