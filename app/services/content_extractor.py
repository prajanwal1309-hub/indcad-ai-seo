"""
MODULE 2: CONTENT EXTRACTOR

Given a news_articles row, fetches the source URL and extracts a clean,
structured representation of the article: title, date, headings, body text,
author, and image URLs - with navigation, ads, scripts, cookie banners, and
footers stripped out.

Uses newspaper4k for the primary extraction pass (it already handles most
boilerplate removal well) and falls back to a manual BeautifulSoup pass if
newspaper4k fails to produce usable text.
"""
from dataclasses import dataclass, field
from datetime import datetime

from bs4 import BeautifulSoup

from app.core.logging_config import logger
from app.utils.http_client import safe_get
from app.utils.text_utils import clean_whitespace, word_count

# Tags/selectors that are always noise and must never end up in extracted content.
NOISE_SELECTORS = [
    "nav", "header", "footer", "script", "style", "noscript", "iframe", "form",
    "[class*='cookie']", "[id*='cookie']", "[class*='banner']",
    "[class*='advert']", "[id*='advert']", "[class*='ads']",
    "[class*='nav']", "[class*='menu']", "[class*='breadcrumb']",
    "[class*='sidebar']", "[class*='share']", "[class*='social']",
    "[class*='comment']", "[class*='newsletter-signup']",
]


@dataclass
class ExtractedContent:
    title: str = ""
    published_date: datetime | None = None
    author: str | None = None
    headings: list[str] = field(default_factory=list)
    body_text: str = ""
    body_paragraphs: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    word_count: int = 0
    source_url: str = ""
    extraction_method: str = ""

    def is_usable(self, min_words: int = 80) -> bool:
        return bool(self.body_text) and self.word_count >= min_words


class ContentExtractor:
    def extract(self, url: str) -> ExtractedContent:
        result = self._extract_with_newspaper(url)
        if result and result.is_usable():
            return result

        logger.info(f"[ContentExtractor] newspaper4k extraction insufficient for {url}, falling back to manual parse")
        fallback = self._extract_with_beautifulsoup(url)
        return fallback or ExtractedContent(source_url=url)

    # ------------------------------------------------------------------
    def _extract_with_newspaper(self, url: str) -> ExtractedContent | None:
        try:
            from newspaper import Article

            article = Article(url)
            article.download()
            article.parse()

            body_text = clean_whitespace(article.text or "")
            paragraphs = [p.strip() for p in body_text.split("\n") if p.strip()]

            headings = []
            if article.html:
                soup = BeautifulSoup(article.html, "lxml")
                self._strip_noise(soup)
                headings = [
                    clean_whitespace(h.get_text(separator=" "))
                    for h in soup.find_all(["h1", "h2", "h3"])
                    if clean_whitespace(h.get_text(separator=" "))
                ]

            return ExtractedContent(
                title=clean_whitespace(article.title or ""),
                published_date=article.publish_date,
                author=", ".join(article.authors) if article.authors else None,
                headings=headings,
                body_text=body_text,
                body_paragraphs=paragraphs,
                images=[img for img in article.images if img][:15],
                word_count=word_count(body_text),
                source_url=url,
                extraction_method="newspaper4k",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[ContentExtractor] newspaper4k failed for {url}: {exc}")
            return None

    # ------------------------------------------------------------------
    def _extract_with_beautifulsoup(self, url: str) -> ExtractedContent | None:
        response = safe_get(url)
        if response is None:
            return None

        soup = BeautifulSoup(response.content, "lxml")
        self._strip_noise(soup)

        title_tag = soup.find("h1") or soup.find("title")
        title = clean_whitespace(title_tag.get_text(separator=" ")) if title_tag else ""

        main = (
            soup.find("main")
            or soup.find("article")
            or soup.find(attrs={"role": "main"})
            or soup.find(id="content")
            or soup.find(class_="content")
            or soup.body
        )
        if main is None:
            return ExtractedContent(title=title, source_url=url, extraction_method="beautifulsoup_fallback")

        headings = [
            clean_whitespace(h.get_text(separator=" "))
            for h in main.find_all(["h1", "h2", "h3"])
            if clean_whitespace(h.get_text(separator=" "))
        ]

        paragraphs = [
            clean_whitespace(p.get_text(separator=" "))
            for p in main.find_all("p")
            if clean_whitespace(p.get_text(separator=" "))
        ]
        body_text = "\n\n".join(paragraphs)

        images = []
        for img in main.find_all("img", src=True):
            src = img["src"].strip()
            if src and not src.startswith("data:"):
                images.append(src)

        return ExtractedContent(
            title=title,
            headings=headings,
            body_text=body_text,
            body_paragraphs=paragraphs,
            images=images[:15],
            word_count=word_count(body_text),
            source_url=url,
            extraction_method="beautifulsoup_fallback",
        )

    @staticmethod
    def _strip_noise(soup: BeautifulSoup) -> None:
        for selector in NOISE_SELECTORS:
            for tag in soup.select(selector):
                tag.decompose()
