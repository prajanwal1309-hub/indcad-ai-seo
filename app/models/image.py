from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import ImageStatus


class Image(Base):
    __tablename__ = "images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    generated_article_id: Mapped[int] = mapped_column(
        ForeignKey("generated_articles.id", ondelete="CASCADE"), nullable=False, index=True
    )

    image_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # featured | instagram | pinterest | facebook_cover | twitter

    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    local_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    wordpress_media_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wordpress_media_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    alt_text: Mapped[str | None] = mapped_column(String(300), nullable=True)

    status: Mapped[ImageStatus] = mapped_column(
        Enum(ImageStatus, name="image_status_enum", values_callable=lambda e: [m.value for m in e]),
        default=ImageStatus.PENDING, nullable=False, index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    generated_article: Mapped["GeneratedArticle"] = relationship(back_populates="images")

    def __repr__(self) -> str:
        return f"<Image id={self.id} type={self.image_type} status={self.status}>"