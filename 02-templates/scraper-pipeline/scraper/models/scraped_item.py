"""
SQLAlchemy model for scraped items.
Replace/extend with your actual data schema.
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, func, Index
from scraper.core.database import Base


class ScrapedItem(Base):
    """Stores individual scraped records."""

    __tablename__ = "scraped_items"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, unique=True)
    source_url = Column(Text, nullable=True)
    scraped_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        Index("ix_scraped_items_scraped_at", "scraped_at"),
    )

    def __repr__(self) -> str:
        return f"<ScrapedItem id={self.id} title={self.title[:40]!r}>"
