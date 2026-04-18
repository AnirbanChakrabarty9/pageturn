from sqlalchemy.orm import Session

from app.models.borrowing import Borrowing, BorrowStatus
from app.repositories.book_repository import BookRepository
from app.repositories.borrowing_repository import BorrowingRepository
from app.repositories.member_repository import MemberRepository
from app.services.exceptions import (
    NotFoundError,
    PreconditionFailedError,
    ValidationError,
)

# Business rule: prevents members from hoarding books
MAX_ACTIVE_BORROWS_PER_MEMBER = 5


class BorrowingService:
    """Business logic for borrowing and returning books.

    Handles all the validation: member status, availability checks, limits,
    and inventory updates. Orchestrates the transaction across multiple repos.
    """

    def __init__(self, session: Session):
        self.borrowing_repo = BorrowingRepository(session)
        self.book_repo = BookRepository(session)
        self.member_repo = MemberRepository(session)

    def borrow_book(self, book_id: int, member_id: int) -> Borrowing:
        """Create a borrowing record with comprehensive validation.

        Checks: book exists, member exists and is active, no duplicate active borrow,
        member hasn't exceeded limit, copies available. Updates inventory on success.
        """
        if not book_id or not member_id:
            raise ValidationError("Both book_id and member_id are required.")

        # Verify the book exists
        book = self.book_repo.get_by_id(book_id)
        if not book:
            raise NotFoundError(f"Book with id {book_id} not found.")

        # Verify the member exists and is active (soft-deleted members can't borrow)
        member = self.member_repo.get_by_id(member_id)
        if not member:
            raise NotFoundError(f"Member with id {member_id} not found.")
        if not member.is_active:
            raise PreconditionFailedError(
                f"Member '{member.name}' (id={member_id}) is inactive "
                f"and cannot borrow books."
            )

        # Prevent duplicate active borrows of the same book
        existing = self.borrowing_repo.find_active_borrow(book_id, member_id)
        if existing:
            raise PreconditionFailedError(
                f"Member already has this book checked out (borrowing id={existing.id})."
            )

        # Enforce per-member borrow limit
        active_count = self.borrowing_repo.count_active_borrows(member_id)
        if active_count >= MAX_ACTIVE_BORROWS_PER_MEMBER:
            raise PreconditionFailedError(
                f"Member has reached the maximum of {MAX_ACTIVE_BORROWS_PER_MEMBER} "
                f"active borrows."
            )

        # Check availability
        if book.available_copies <= 0:
            raise PreconditionFailedError(
                f"No copies of '{book.title}' are currently available."
            )

        # All checks passed — create the borrowing and decrement stock atomically
        self.book_repo.decrement_available(book)
        borrowing = self.borrowing_repo.create(book_id, member_id)

        # Attach the related objects for the response (populated by joinedload in repo)
        borrowing.book = book
        borrowing.member = member
        return borrowing

    def return_book(self, borrowing_id: int) -> Borrowing:
        """Mark a borrowing as returned and free up inventory.

        Prevents double-returns. Updates inventory atomically with borrowing status.
        """
        if not borrowing_id:
            raise ValidationError("borrowing_id is required.")

        borrowing = self.borrowing_repo.get_by_id(borrowing_id)
        if not borrowing:
            raise NotFoundError(f"Borrowing record with id {borrowing_id} not found.")

        # Prevent idempotent returns (can't return twice)
        if borrowing.status == BorrowStatus.RETURNED.value:
            raise PreconditionFailedError(
                f"This book has already been returned "
                f"(returned at {borrowing.returned_at})."
            )

        # Mark as returned and restore a copy to inventory atomically
        self.borrowing_repo.mark_returned(borrowing)
        self.book_repo.increment_available(borrowing.book)
        return borrowing

    def list_borrowings(
        self,
        cursor: int = 0,
        page_size: int = 20,
        member_id: int | None = None,
        book_id: int | None = None,
        status: str = "",
    ) -> list[Borrowing]:
        """List borrowings with optional filters.

        Status is validated against the BorrowStatus enum.
        Page size is capped at 100 for performance.
        """
        # Cap page size to prevent huge query results
        size = min(page_size, 100) if page_size > 0 else 20

        # Validate status filter if provided
        status_filter = None
        if status:
            valid = {s.value for s in BorrowStatus}
            if status not in valid:
                raise ValidationError(
                    f"Invalid status '{status}'. Must be one of: {', '.join(valid)}."
                )
            status_filter = status

        return self.borrowing_repo.list_borrowings(
            cursor=cursor,
            page_size=size,
            member_id=member_id if member_id else None,
            book_id=book_id if book_id else None,
            status=status_filter,
        )
