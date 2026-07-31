"""
Shared enums used by SQLAlchemy models across the platform.
"""
import enum


class NewsStatus(str, enum.Enum):
    NEW = "new"
    EXTRACTED = "extracted"
    GENERATED = "generated"
    PUBLISHED = "published"
    FAILED = "failed"
    SKIPPED = "skipped"


class ArticleStatus(str, enum.Enum):
    DRAFT = "draft"
    READY = "ready"
    PUBLISHED = "published"
    FAILED = "failed"
    ARCHIVED = "archived"


class ImageStatus(str, enum.Enum):
    PENDING = "pending"
    GENERATED = "generated"
    UPLOADED = "uploaded"
    FAILED = "failed"


class SocialPlatform(str, enum.Enum):
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    PINTEREST = "pinterest"
    THREADS = "threads"
    YOUTUBE = "youtube"
    EMAIL = "email"


class SocialStatus(str, enum.Enum):
    DRAFT = "draft"
    QUEUED = "queued"
    POSTED = "posted"
    FAILED = "failed"


class JobStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class LogLevel(str, enum.Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class PublishAction(str, enum.Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    PUBLISH = "publish"
    DRAFT = "draft"
