"""
Example SQLAlchemy model — replace with your actual models.
"""

from sqlalchemy import Boolean, Column, DateTime, Integer, String, func

from app.core.database import Base


class ExampleItem(Base):
    """Example database model — demonstrates Exotica schema conventions."""

    __tablename__ = "example_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(String(1000), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self) -> str:
        """String representation."""
        return f"<ExampleItem id={self.id} name={self.name!r}>"
