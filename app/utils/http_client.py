"""
Shared HTTP client wrapper with retry/backoff, timeouts, and a consistent
User-Agent, used by every module that talks to an external HTTP endpoint
(news sources, WordPress, Google APIs).
"""
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config.settings import settings
from app.core.logging_config import logger

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; IndcadSEOBot/1.0; "
        "+https://indcad.com/bot)"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml,application/rss+xml;q=0.9,*/*;q=0.8",
}


class HttpClientError(Exception):
    """Raised when an HTTP request fails after all retries are exhausted."""


@retry(
    reraise=True,
    stop=stop_after_attempt(settings.HTTP_RETRY_ATTEMPTS),
    wait=wait_exponential(multiplier=settings.HTTP_RETRY_BACKOFF_SECONDS, min=1, max=30),
    retry=retry_if_exception_type((requests.RequestException,)),
)
def http_get(url: str, params: dict | None = None, headers: dict | None = None, timeout: int | None = None) -> requests.Response:
    merged_headers = {**DEFAULT_HEADERS, **(headers or {})}
    resp = requests.get(
        url,
        params=params,
        headers=merged_headers,
        timeout=timeout or settings.HTTP_REQUEST_TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    return resp


@retry(
    reraise=True,
    stop=stop_after_attempt(settings.HTTP_RETRY_ATTEMPTS),
    wait=wait_exponential(multiplier=settings.HTTP_RETRY_BACKOFF_SECONDS, min=1, max=30),
    retry=retry_if_exception_type((requests.RequestException,)),
)
def http_post(
    url: str,
    json_body: dict | None = None,
    data: dict | None = None,
    files: dict | None = None,
    headers: dict | None = None,
    auth: tuple | None = None,
    timeout: int | None = None,
) -> requests.Response:
    merged_headers = {**DEFAULT_HEADERS, **(headers or {})}
    resp = requests.post(
        url,
        json=json_body,
        data=data,
        files=files,
        headers=merged_headers,
        auth=auth,
        timeout=timeout or settings.HTTP_REQUEST_TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    return resp


@retry(
    reraise=True,
    stop=stop_after_attempt(settings.HTTP_RETRY_ATTEMPTS),
    wait=wait_exponential(multiplier=settings.HTTP_RETRY_BACKOFF_SECONDS, min=1, max=30),
    retry=retry_if_exception_type((requests.RequestException,)),
)
def http_delete(
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    auth: tuple | None = None,
    timeout: int | None = None,
) -> requests.Response:
    merged_headers = {**DEFAULT_HEADERS, **(headers or {})}
    resp = requests.delete(
        url,
        params=params,
        headers=merged_headers,
        auth=auth,
        timeout=timeout or settings.HTTP_REQUEST_TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    return resp


def safe_get(url: str, **kwargs) -> requests.Response | None:
    """Non-raising GET, for the collector where one bad source shouldn't kill the run."""
    try:
        return http_get(url, **kwargs)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"HTTP GET failed for {url}: {exc}")
        return None
