from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class InternalLink(Base):
    """
    Persistent, DB-backed mirror of the internal_links.json config so links
    can also be managed via the Admin API without redeploying.
    """
    __tablename__ = "internal_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    keyword: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    max_per_article: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    def __repr__(self) -> str:
        return f"<InternalLink id={self.id} keyword={self.keyword!r} url={self.url!r}>"
