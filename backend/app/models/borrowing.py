import enum
from datetime import datetime, timedelta, timezone

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class BorrowStatus(str, enum.Enum):
    """Enumeration of borrowing states."""
    BORROWED = "BORROWED"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"


class Borrowing(Base):
    """Records a borrowing transaction.

    RESTRICT on foreign keys ensures we can't delete a book or member
    with active borrowing records. Use soft deletion (is_active) instead.
    """
    __tablename__ = "borrowings"

    id: Mapped[int] = mapped_column(primary_key=True)
    # RESTRICT prevents deletion while books/members are referenced by borrowings
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="RESTRICT"), nullable=False
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(10), default=BorrowStatus.BORROWED.value, nullable=False
    )
    borrowed_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), nullable=False
    )
    # Default: 14-day loan period
    due_date: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc) + timedelta(days=14),
        nullable=False,
    )
    # NULL when still borrowed, populated on return
    returned_at: Mapped[datetime | None] = mapped_column(default=None)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    book = relationship("Book", back_populates="borrowings")
    member = relationship("Member", back_populates="borrowings")

    __table_args__ = (
        # Sanity check: return date must be >= borrow date
        CheckConstraint(
            "returned_at IS NULL OR returned_at >= borrowed_at",
            name="return_after_borrow",
        ),
        # Fast lookup of active borrows per member (WHERE returned_at IS NULL)
        Index(
            "idx_borrowings_member_active",
            "member_id",
            "returned_at",
            postgresql_where="returned_at IS NULL",
        ),
        # Fast lookup of active borrows per book (for availability checks)
        Index(
            "idx_borrowings_book_active",
            "book_id",
            "returned_at",
            postgresql_where="returned_at IS NULL",
        ),
        # Support overdue book queries
        Index(
            "idx_borrowings_overdue",
            "status",
            "due_date",
            postgresql_where="status = 'OVERDUE'",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<Borrowing(id={self.id}, book_id={self.book_id}, "
            f"member_id={self.member_id}, status='{self.status}')>"
        )
