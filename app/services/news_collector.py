"""
MODULE 1: NEWS COLLECTOR

Polls every source configured in app.config.news_sources, parses RSS feeds
(feedparser) or scrapes HTML listing pages (BeautifulSoup) depending on the
source's feed_type, de-duplicates against existing rows by URL, and stores
new items into the news_articles table with status=NEW.
"""
from datetime import datetime, timezone
from time import mktime

import feedparser
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.config.news_sources import NEWS_SOURCES, NewsSource
from app.core.logging_config import logger
from app.models.enums import NewsStatus
from app.models.log import Log
from app.models.enums import LogLevel
from app.models.news_article import NewsArticle
from app.utils.http_client import safe_get
from app.utils.text_utils import clean_whitespace, truncate


class NewsCollector:
    """Orchestrates fetching from every configured news source."""

    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------
    def collect_all(self) -> dict:
        """
        Fetch every configured source. Returns a summary dict:
        {"fetched": int, "new": int, "duplicates": int, "errors": int, "by_source": {...}}
        """
        summary = {"fetched": 0, "new": 0, "duplicates": 0, "errors": 0, "by_source": {}}

        for source in NEWS_SOURCES:
            try:
                items = self._collect_source(source)
                new_count = 0
                dup_count = 0
                for item in items:
                    created = self._store_if_new(item, source)
                    if created:
                        new_count += 1
                    else:
                        dup_count += 1

                summary["fetched"] += len(items)
                summary["new"] += new_count
                summary["duplicates"] += dup_count
                summary["by_source"][source["key"]] = {
                    "fetched": len(items),
                    "new": new_count,
                    "duplicates": dup_count,
                }
                logger.info(
                    f"[NewsCollector] {source['name']}: fetched={len(items)} new={new_count} dup={dup_count}"
                )
            except Exception as exc:  # noqa: BLE001
                summary["errors"] += 1
                logger.error(f"[NewsCollector] Failed to collect {source['name']}: {exc}")
                self._log(LogLevel.ERROR, f"Failed to collect source {source['key']}: {exc}")

        self.db.commit()
        return summary

    def collect_source_by_key(self, source_key: str) -> dict:
        source = next((s for s in NEWS_SOURCES if s["key"] == source_key), None)
        if not source:
            raise ValueError(f"Unknown news source key: {source_key}")

        items = self._collect_source(source)
        new_count = 0
        for item in items:
            if self._store_if_new(item, source):
                new_count += 1
        self.db.commit()
        return {"source": source_key, "fetched": len(items), "new": new_count}

    # ------------------------------------------------------------------
    # Internal: dispatch by feed type
    # ------------------------------------------------------------------
    def _collect_source(self, source: NewsSource) -> list[dict]:
        if source["feed_type"] == "rss":
            return self._parse_rss(source)
        return self._parse_html_listing(source)

    def _parse_rss(self, source: NewsSource) -> list[dict]:
        response = safe_get(source["url"])
        if response is None:
            return []

        parsed = feedparser.parse(response.content)
        items = []
        for entry in parsed.entries:
            title = clean_whitespace(getattr(entry, "title", "") or "")
            link = getattr(entry, "link", "") or ""
            if not title or not link:
                continue

            published_at = None
            if getattr(entry, "published_parsed", None):
                published_at = datetime.fromtimestamp(mktime(entry.published_parsed), tz=timezone.utc)
            elif getattr(entry, "updated_parsed", None):
                published_at = datetime.fromtimestamp(mktime(entry.updated_parsed), tz=timezone.utc)

            summary_raw = getattr(entry, "summary", "") or ""
            summary_text = truncate(
                clean_whitespace(BeautifulSoup(summary_raw, "lxml").get_text(separator=" ")), 800
            )

            items.append(
                {
                    "title": title,
                    "url": link,
                    "published_at": published_at,
                    "summary": summary_text,
                }
            )
        return items

    def _parse_html_listing(self, source: NewsSource) -> list[dict]:
        """
        Generic HTML listing scraper. Government/PNP sites don't expose RSS,
        so this uses a heuristic: collect <a> tags whose href looks like a
        content page and whose visible text is long enough to be a headline.
        Per-source CSS selectors can be tightened later without touching
        the collector logic itself (see README "Tuning HTML sources").
        """
        response = safe_get(source["url"])
        if response is None:
            return []

        soup = BeautifulSoup(response.content, "lxml")
        base = source["url"]
        seen_urls = set()
        items = []

        candidates = soup.select("main a[href], article a[href], .content a[href], #content a[href]")
        if not candidates:
            candidates = soup.select("a[href]")

        for a in candidates:
            href = a.get("href", "").strip()
            text = clean_whitespace(a.get_text(separator=" "))

            if not href or not text or len(text) < 20:
                continue
            if href.startswith("#") or href.lower().startswith(("mailto:", "tel:", "javascript:")):
                continue

            full_url = self._resolve_url(base, href)
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            items.append(
                {
                    "title": truncate(text, 300),
                    "url": full_url,
                    "published_at": None,
                    "summary": None,
                }
            )

        # HTML listing pages can be noisy; cap to a sane number per run.
        return items[:40]

    @staticmethod
    def _resolve_url(base: str, href: str) -> str:
        from urllib.parse import urljoin

        return urljoin(base, href)

    # ------------------------------------------------------------------
    # Internal: persistence / dedupe
    # ------------------------------------------------------------------
    def _store_if_new(self, item: dict, source: NewsSource) -> bool:
        exists = self.db.execute(select(NewsArticle.id).where(NewsArticle.url == item["url"])).first()
        if exists:
            return False

        article = NewsArticle(
            title=item["title"],
            url=item["url"],
            source=source["name"],
            source_key=source["key"],
            category=source["category"],
            published_at=item.get("published_at"),
            summary=item.get("summary"),
            status=NewsStatus.NEW,
        )
        self.db.add(article)
        self.db.flush()
        return True

    def _log(self, level: LogLevel, message: str, context: dict | None = None) -> None:
        self.db.add(Log(level=level, module="news_collector", message=message, context=context))
