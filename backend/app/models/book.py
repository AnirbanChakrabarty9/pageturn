from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    author: Mapped[str] = mapped_column(String(300), nullable=False)
    isbn: Mapped[str | None] = mapped_column(String(13), unique=True)
    publisher: Mapped[str | None] = mapped_column(String(300))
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
        CheckConstraint("total_copies > 0", name="positive_total"),
        CheckConstraint(
            "available_copies >= 0 AND available_copies <= total_copies",
            name="available_within_bounds",
        ),
        Index("idx_books_isbn", "isbn", postgresql_where="isbn IS NOT NULL"),
    )

    def __repr__(self) -> str:
        return f"<Book(id={self.id}, title='{self.title}', author='{self.author}')>"
