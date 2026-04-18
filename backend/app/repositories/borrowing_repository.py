from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.models.borrowing import Borrowing, BorrowStatus


class BorrowingRepository:
    """Data access layer for borrowing operations."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, book_id: int, member_id: int) -> Borrowing:
        borrowing = Borrowing(book_id=book_id, member_id=member_id)
        self.session.add(borrowing)
        self.session.flush()
        return borrowing

    def get_by_id(self, borrowing_id: int) -> Borrowing | None:
        """Fetch a borrowing record with eager-loaded relationships.

        Joinedload prevents N+1 queries when accessing book and member.
        """
        return (
            self.session.query(Borrowing)
            .options(joinedload(Borrowing.book), joinedload(Borrowing.member))
            .filter(Borrowing.id == borrowing_id)
            .first()
        )

    def find_active_borrow(self, book_id: int, member_id: int) -> Borrowing | None:
        """Check if a member currently has this book checked out."""
        return (
            self.session.query(Borrowing)
            .filter(
                Borrowing.book_id == book_id,
                Borrowing.member_id == member_id,
                Borrowing.returned_at.is_(None),
            )
            .first()
        )

    def mark_returned(self, borrowing: Borrowing) -> Borrowing:
        borrowing.status = BorrowStatus.RETURNED.value
        borrowing.returned_at = datetime.now(timezone.utc)
        self.session.flush()
        return borrowing

    def list_borrowings(
        self,
        cursor: int = 0,
        page_size: int = 20,
        member_id: int | None = None,
        book_id: int | None = None,
        status: str | None = None,
    ) -> list[Borrowing]:
        """List borrowings with filtering and cursor-based pagination.

        Always eager-loads book and member to avoid N+1 queries.
        """
        query = (
            self.session.query(Borrowing)
            .options(joinedload(Borrowing.book), joinedload(Borrowing.member))
        )

        # Keyset pagination
        if cursor > 0:
            query = query.filter(Borrowing.id > cursor)

        # Optional filters
        if member_id:
            query = query.filter(Borrowing.member_id == member_id)

        if book_id:
            query = query.filter(Borrowing.book_id == book_id)

        if status:
            query = query.filter(Borrowing.status == status)

        return query.order_by(Borrowing.id).limit(page_size).all()

    def count_active_borrows(self, member_id: int) -> int:
        """Count how many books a member currently has checked out."""
        return (
            self.session.query(Borrowing)
            .filter(
                Borrowing.member_id == member_id,
                Borrowing.returned_at.is_(None),
            )
            .count()
        )
