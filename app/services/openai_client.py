"""
Thin wrapper around the OpenAI SDK used by every AI-driven module
(AI Content Writer, Programmatic SEO, Image Generation).
Centralizes model selection, retry behaviour, and error logging.
"""
import json

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config.settings import settings
from app.core.logging_config import logger

_client: OpenAI | None = None


def get_openai_client() -> OpenAI:
    global _client
    if _client is None:
        if not settings.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is not configured. Set it in your .env file.")
        _client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


@retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=20))
def generate_json(
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> dict:
    """
    Calls the chat completion API with a system+user prompt and expects a
    single JSON object back (uses response_format=json_object). Returns the
    parsed dict. Raises on malformed JSON after retries are exhausted.
    """
    client = get_openai_client()
    response = client.chat.completions.create(
        model=model or settings.OPENAI_TEXT_MODEL,
        max_tokens=max_tokens or settings.OPENAI_MAX_TOKENS,
        temperature=temperature if temperature is not None else settings.OPENAI_TEMPERATURE,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    raw = response.choices[0].message.content or "{}"
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error(f"[OpenAIClient] Failed to parse JSON response: {exc}\nRaw content: {raw[:500]}")
        raise


@retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=20))
def generate_text(system_prompt: str, user_prompt: str, model: str | None = None, max_tokens: int | None = None) -> str:
    client = get_openai_client()
    response = client.chat.completions.create(
        model=model or settings.OPENAI_TEXT_MODEL,
        max_tokens=max_tokens or settings.OPENAI_MAX_TOKENS,
        temperature=settings.OPENAI_TEMPERATURE,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return (response.choices[0].message.content or "").strip()


@retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=20))
def generate_image(prompt: str, size: str = "1024x1024", model: str | None = None) -> bytes:
    """Generates an image and returns raw PNG bytes."""
    import base64

    client = get_openai_client()
    response = client.images.generate(
        model=model or settings.OPENAI_IMAGE_MODEL,
        prompt=prompt,
        size=size,
        n=1,
    )
    b64 = response.data[0].b64_json
    if not b64:
        raise RuntimeError("OpenAI image API returned no image data")
    return base64.b64decode(b64)
