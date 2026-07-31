"""
Shared text-processing helpers: slugify, whitespace cleanup, truncation,
and simple HTML stripping used across the content pipeline.
"""
import re

from slugify import slugify as _slugify


def slugify(value: str, max_length: int = 90) -> str:
    return _slugify(value, max_length=max_length, word_boundary=True, save_order=True)


def clean_whitespace(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def truncate(text: str, max_len: int, suffix: str = "...") -> str:
    if not text or len(text) <= max_len:
        return text or ""
    return text[: max_len - len(suffix)].rsplit(" ", 1)[0] + suffix


def strip_html_tags(html: str) -> str:
    from bs4 import BeautifulSoup

    return clean_whitespace(BeautifulSoup(html or "", "lxml").get_text(separator=" "))


def word_count(text: str) -> int:
    return len((text or "").split())
