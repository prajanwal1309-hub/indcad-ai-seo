"""
MODULE 5: INTERNAL LINKING

Loads the configurable keyword -> URL map (DB table `internal_links` takes
precedence if it has active rows; otherwise falls back to
app/config/internal_links.json), then scans generated article text and
inserts HTML anchor tags for the first N occurrences of each keyword
(N = max_per_article, default 1), skipping any keyword that's already
inside an existing <a> tag.
"""
import json
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.logging_config import logger
from app.models.internal_link import InternalLink


class InternalLinkRule:
    __slots__ = ("keyword", "url", "max_per_article")

    def __init__(self, keyword: str, url: str, max_per_article: int = 1):
        self.keyword = keyword
        self.url = url
        self.max_per_article = max_per_article


class InternalLinkingEngine:
    def __init__(self, db: Session | None = None):
        self.db = db
        self.rules: list[InternalLinkRule] = self._load_rules()

    # ------------------------------------------------------------------
    def _load_rules(self) -> list[InternalLinkRule]:
        if self.db is not None:
            db_rules = self.db.execute(
                select(InternalLink).where(InternalLink.is_active.is_(True))
            ).scalars().all()
            if db_rules:
                # Longer keywords first so more specific phrases match before shorter substrings.
                sorted_rules = sorted(db_rules, key=lambda r: len(r.keyword), reverse=True)
                return [InternalLinkRule(r.keyword, r.url, r.max_per_article) for r in sorted_rules]

        return self._load_rules_from_json()

    @staticmethod
    def _load_rules_from_json() -> list[InternalLinkRule]:
        path = Path(settings.INTERNAL_LINKING_CONFIG_PATH)
        if not path.exists():
            logger.warning(f"[InternalLinking] Config file not found at {path}, no links will be inserted.")
            return []

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        entries = data.get("links", [])
        rules = [
            InternalLinkRule(e["keyword"], e["url"], e.get("max_per_article", 1))
            for e in entries
        ]
        rules.sort(key=lambda r: len(r.keyword), reverse=True)
        return rules

    # ------------------------------------------------------------------
    def apply_links(self, html_or_text: str) -> tuple[str, dict]:
        """
        Inserts anchor tags into the given content.
        Returns (linked_content, stats) where stats maps keyword -> count inserted.
        Safe to call on plain text (it will wrap matches in <a> tags, turning
        the content into lightweight HTML) or on content that already
        contains <a>...</a> tags (those spans are protected from re-matching).
        """
        if not html_or_text or not self.rules:
            return html_or_text, {}

        content = html_or_text
        stats: dict[str, int] = {}

        # Protect existing anchor tags so we never nest links or re-link
        # keywords that are already part of a link's visible text.
        placeholder_map: dict[str, str] = {}

        def _protect(match: re.Match) -> str:
            token = f"__PROTECTED_LINK_{len(placeholder_map)}__"
            placeholder_map[token] = match.group(0)
            return token

        content = re.sub(r"<a\b[^>]*>.*?</a>", _protect, content, flags=re.IGNORECASE | re.DOTALL)

        for rule in self.rules:
            inserted = 0
            pattern = re.compile(rf"\b({re.escape(rule.keyword)})\b", flags=re.IGNORECASE)

            def _replace(match: re.Match, rule=rule) -> str:
                nonlocal inserted
                if inserted >= rule.max_per_article:
                    return match.group(0)
                inserted += 1
                return f'<a href="{rule.url}" title="{rule.keyword}">{match.group(1)}</a>'

            content = pattern.sub(_replace, content, count=rule.max_per_article)
            if inserted:
                stats[rule.keyword] = inserted

        # Restore protected anchors.
        for token, original in placeholder_map.items():
            content = content.replace(token, original)

        return content, stats
