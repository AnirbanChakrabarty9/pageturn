from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Book(Base):
    """Represents a book in the library collection.

    Maintains both total_copies (inventory count) and available_copies
    (number currently not borrowed). Database constraints ensure consistency.
    """
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    author: Mapped[str] = mapped_column(String(300), nullable=False)
    isbn: Mapped[str | None] = mapped_column(String(13), unique=True)
    publisher: Mapped[str | None] = mapped_column(String(300))
    # Track both total inventory and what's available for checkout
    total_copies: Mapped[int] = mapped_column(default=1, nullable=False)
    available_copies: Mapped[int] = mapped_column(default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    borrowings = relationship("Borrowing", back_populates="book")

    __table_args__ = (
        # Ensure we never have zero or negative total copies
        CheckConstraint("total_copies > 0", name="positive_total"),
        # Prevent data corruption: available can't exceed total or go negative
        CheckConstraint(
            "available_copies >= 0 AND available_copies <= total_copies",
            name="available_within_bounds",
        ),
        # Speed up lookups by ISBN (only on non-null values)
        Index("idx_books_isbn", "isbn", postgresql_where="isbn IS NOT NULL"),
    )

    def __repr__(self) -> str:
        return f"<Book(id={self.id}, title='{self.title}', author='{self.author}')>"
