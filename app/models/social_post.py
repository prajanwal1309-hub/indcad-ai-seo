from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import SocialPlatform, SocialStatus


class SocialPost(Base):
    __tablename__ = "social_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    generated_article_id: Mapped[int] = mapped_column(
        ForeignKey("generated_articles.id", ondelete="CASCADE"), nullable=False, index=True
    )

    platform: Mapped[SocialPlatform] = mapped_column(
        Enum(SocialPlatform, name="social_platform_enum", values_callable=lambda e: [m.value for m in e]),
        nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[SocialStatus] = mapped_column(
        Enum(SocialStatus, name="social_status_enum", values_callable=lambda e: [m.value for m in e]),
        default=SocialStatus.DRAFT, nullable=False, index=True
    )
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    generated_article: Mapped["GeneratedArticle"] = relationship(back_populates="social_posts")

    def __repr__(self) -> str:
        return f"<SocialPost id={self.id} platform={self.platform} status={self.status}>"