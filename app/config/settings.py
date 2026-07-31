"""
Central application settings.
Loads and validates every environment variable used across the platform.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    APP_NAME: str = "INDCAD AI SEO Platform"
    APP_ENV: str = "production"
    APP_DEBUG: bool = False
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_SECRET_KEY: str = "insecure-dev-key"
    ADMIN_API_KEY: str = "insecure-dev-admin-key"
    TIMEZONE: str = "America/Toronto"

    # Database
    DATABASE_URL: str = "postgresql+psycopg2://indcad:indcad@localhost:5432/indcad_seo"

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_TEXT_MODEL: str = "gpt-4o"
    OPENAI_IMAGE_MODEL: str = "gpt-image-1"
    OPENAI_MAX_TOKENS: int = 4000
    OPENAI_TEMPERATURE: float = 0.7

    # WordPress
    WORDPRESS_BASE_URL: str = ""
    WORDPRESS_USERNAME: str = ""
    WORDPRESS_APP_PASSWORD: str = ""
    WORDPRESS_DEFAULT_STATUS: str = "draft"
    WORDPRESS_DEFAULT_CATEGORY_ID: int = 1
    WORDPRESS_TIMEOUT_SECONDS: int = 30

    # Google Search Console
    GOOGLE_APPLICATION_CREDENTIALS: str = "./secrets/google-service-account.json"
    GSC_SITE_URL: str = ""
    GSC_ENABLED: bool = True

    # Google Analytics
    GA4_PROPERTY_ID: str = ""
    GA4_ENABLED: bool = True

    # Scheduler
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_INTERVAL_HOURS: int = 1
    SCHEDULER_MAX_ARTICLES_PER_RUN: int = 5

    # Site / internal linking
    SITE_BASE_URL: str = "https://indcad.com"
    INTERNAL_LINKING_CONFIG_PATH: str = "./app/config/internal_links.json"

    # Social
    INSTAGRAM_ENABLED: bool = False
    FACEBOOK_ENABLED: bool = False
    LINKEDIN_ENABLED: bool = False
    TWITTER_ENABLED: bool = False
    PINTEREST_ENABLED: bool = False

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "./logs"
    LOG_RETENTION_DAYS: int = 30

    # Retry / rate limiting
    HTTP_RETRY_ATTEMPTS: int = 3
    HTTP_RETRY_BACKOFF_SECONDS: int = 2
    HTTP_REQUEST_TIMEOUT_SECONDS: int = 20


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton so .env is parsed only once."""
    return Settings()


settings = get_settings()
