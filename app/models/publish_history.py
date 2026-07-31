from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import PublishAction


class PublishHistory(Base):
    __tablename__ = "publish_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    generated_article_id: Mapped[int] = mapped_column(
        ForeignKey("generated_articles.id", ondelete="CASCADE"), nullable=False, index=True
    )

    action: Mapped[PublishAction] = mapped_column(
        Enum(PublishAction, name="publish_action_enum", values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    wordpress_post_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wordpress_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    response_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Google Search Console follow-up, stored alongside publish events
    gsc_submitted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gsc_index_status: Mapped[str | None] = mapped_column(String(200), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    generated_article: Mapped["GeneratedArticle"] = relationship(back_populates="publish_history")

    def __repr__(self) -> str:
        return f"<PublishHistory id={self.id} action={self.action} success={self.success}>"