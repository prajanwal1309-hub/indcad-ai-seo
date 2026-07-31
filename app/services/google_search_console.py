"""
MODULE 9: GOOGLE SEARCH CONSOLE (+ GA4 for the Dashboard)

Wraps the Search Console API (indexing/URL inspection) using a service
account. Requires GOOGLE_APPLICATION_CREDENTIALS to point at a service
account JSON key that has been added as an Owner/Full user on the target
GSC property.

Also provides a thin GA4 Data API reader used purely for the Dashboard's
"Traffic" panel (Module 14).
"""
from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.logging_config import logger

SEARCH_CONSOLE_SCOPES = ["https://www.googleapis.com/auth/webmasters"]
GA4_SCOPES = ["https://www.googleapis.com/auth/analytics.readonly"]


class GoogleSearchConsoleClient:
    def __init__(self, db: Session):
        self.db = db
        self._service = None

    def is_configured(self) -> bool:
        return settings.GSC_ENABLED and bool(settings.GSC_SITE_URL) and Path(
            settings.GOOGLE_APPLICATION_CREDENTIALS
        ).exists()

    def _get_service(self):
        if self._service is not None:
            return self._service

        if not Path(settings.GOOGLE_APPLICATION_CREDENTIALS).exists():
            raise RuntimeError(
                f"Google service account credentials not found at "
                f"{settings.GOOGLE_APPLICATION_CREDENTIALS}. Set GOOGLE_APPLICATION_CREDENTIALS."
            )

        credentials = service_account.Credentials.from_service_account_file(
            settings.GOOGLE_APPLICATION_CREDENTIALS, scopes=SEARCH_CONSOLE_SCOPES
        )
        self._service = build("searchconsole", "v1", credentials=credentials, cache_discovery=False)
        return self._service

    # ------------------------------------------------------------------
    def submit_url(self, url: str, generated_article_id: int | None = None) -> dict:
        """
        Requests indexing/re-crawl for a URL. The public Search Console API
        does not expose a direct "submit for indexing" endpoint; the
        supported approach is to request re-inspection, which prompts
        Google to re-evaluate the URL, and to ensure it is present in the
        sitemap submitted via `submit_sitemap`.
        """
        result = self.inspect_url(url)
        success = result.get("success", False)
        logger.info(f"[GSC] Submit/inspect requested for {url}: success={success}")
        return result

    def inspect_url(self, url: str) -> dict:
        try:
            service = self._get_service()
            body = {"inspectionUrl": url, "siteUrl": settings.GSC_SITE_URL}
            response = service.urlInspection().index().inspect(body=body).execute()

            index_status = (
                response.get("inspectionResult", {})
                .get("indexStatusResult", {})
                .get("verdict", "UNKNOWN")
            )
            return {"success": True, "url": url, "verdict": index_status, "raw": response}
        except HttpError as exc:
            logger.error(f"[GSC] URL inspection failed for {url}: {exc}")
            return {"success": False, "url": url, "error": str(exc)}
        except Exception as exc:  # noqa: BLE001
            logger.error(f"[GSC] URL inspection error for {url}: {exc}")
            return {"success": False, "url": url, "error": str(exc)}

    def submit_sitemap(self, sitemap_url: str) -> dict:
        try:
            service = self._get_service()
            service.sitemaps().submit(siteUrl=settings.GSC_SITE_URL, feedpath=sitemap_url).execute()
            logger.info(f"[GSC] Sitemap submitted: {sitemap_url}")
            return {"success": True, "sitemap_url": sitemap_url}
        except HttpError as exc:
            logger.error(f"[GSC] Sitemap submission failed: {exc}")
            return {"success": False, "sitemap_url": sitemap_url, "error": str(exc)}

    def get_index_errors(self) -> dict:
        try:
            service = self._get_service()
            response = (
                service.searchanalytics()
                .query(
                    siteUrl=settings.GSC_SITE_URL,
                    body={
                        "startDate": "2024-01-01",
                        "endDate": "2030-01-01",
                        "dimensions": ["page"],
                        "rowLimit": 25,
                    },
                )
                .execute()
            )
            return {"success": True, "rows": response.get("rows", [])}
        except HttpError as exc:
            logger.error(f"[GSC] Failed to fetch search analytics: {exc}")
            return {"success": False, "error": str(exc)}


class GA4Client:
    """Minimal read-only GA4 client used by the Dashboard traffic panel."""

    def __init__(self):
        self._client = None

    def is_configured(self) -> bool:
        return settings.GA4_ENABLED and bool(settings.GA4_PROPERTY_ID) and Path(
            settings.GOOGLE_APPLICATION_CREDENTIALS
        ).exists()

    def _get_client(self):
        if self._client is not None:
            return self._client

        from google.analytics.data_v1beta import BetaAnalyticsDataClient

        credentials = service_account.Credentials.from_service_account_file(
            settings.GOOGLE_APPLICATION_CREDENTIALS, scopes=GA4_SCOPES
        )
        self._client = BetaAnalyticsDataClient(credentials=credentials)
        return self._client

    def get_traffic_last_7_days(self) -> dict:
        try:
            from google.analytics.data_v1beta.types import DateRange, Metric, RunReportRequest

            client = self._get_client()
            request = RunReportRequest(
                property=settings.GA4_PROPERTY_ID,
                date_ranges=[DateRange(start_date="7daysAgo", end_date="today")],
                metrics=[Metric(name="activeUsers"), Metric(name="screenPageViews")],
            )
            response = client.run_report(request)
            rows = [
                {"active_users": row.metric_values[0].value, "page_views": row.metric_values[1].value}
                for row in response.rows
            ]
            return {"success": True, "rows": rows}
        except Exception as exc:  # noqa: BLE001
            logger.error(f"[GA4] Failed to fetch traffic report: {exc}")
            return {"success": False, "error": str(exc)}
