"""Tests for BorrowingService business logic.

This is the most important test file — borrowing has the most
edge cases and the highest risk of bugs in production.
"""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta, timezone

from app.models.book import Book
from app.models.borrowing import Borrowing, BorrowStatus
from app.models.member import Member
from app.services.borrowing_service import BorrowingService, MAX_ACTIVE_BORROWS_PER_MEMBER
from app.services.exceptions import (
    NotFoundError,
    PreconditionFailedError,
    ValidationError,
)


def _make_book(**overrides):
    defaults = dict(
        id=1, title="Clean Code", author="Robert Martin",
        total_copies=3, available_copies=2,
    )
    defaults.update(overrides)
    book = MagicMock(spec=Book)
    for k, v in defaults.items():
        setattr(book, k, v)
    return book


def _make_member(**overrides):
    defaults = dict(
        id=1, name="Jane Doe", email="jane@example.com",
        is_active=True,
    )
    defaults.update(overrides)
    member = MagicMock(spec=Member)
    for k, v in defaults.items():
        setattr(member, k, v)
    return member


def _make_borrowing(**overrides):
    defaults = dict(
        id=1, book_id=1, member_id=1,
        status=BorrowStatus.BORROWED.value,
        borrowed_at=datetime.now(timezone.utc),
        due_date=datetime.now(timezone.utc) + timedelta(days=14),
        returned_at=None,
        book=_make_book(), member=_make_member(),
    )
    defaults.update(overrides)
    borrowing = MagicMock(spec=Borrowing)
    for k, v in defaults.items():
        setattr(borrowing, k, v)
    return borrowing


class TestBorrowBook:
    def test_successful_borrow(self, mock_session):
        book = _make_book(available_copies=2)
        member = _make_member()
        borrowing = _make_borrowing()

        svc = BorrowingService(mock_session)
        with patch.object(svc.book_repo, "get_by_id", return_value=book), \
             patch.object(svc.member_repo, "get_by_id", return_value=member), \
             patch.object(svc.borrowing_repo, "find_active_borrow", return_value=None), \
             patch.object(svc.borrowing_repo, "count_active_borrows", return_value=0), \
             patch.object(svc.book_repo, "decrement_available"), \
             patch.object(svc.borrowing_repo, "create", return_value=borrowing):
            result = svc.borrow_book(book_id=1, member_id=1)
            assert result.book_id == 1
            svc.book_repo.decrement_available.assert_called_once_with(book)

    def test_rejects_when_book_not_found(self, mock_session):
        svc = BorrowingService(mock_session)
        with patch.object(svc.book_repo, "get_by_id", return_value=None):
            with pytest.raises(NotFoundError, match="Book"):
                svc.borrow_book(book_id=999, member_id=1)

    def test_rejects_when_member_not_found(self, mock_session):
        book = _make_book()
        svc = BorrowingService(mock_session)
        with patch.object(svc.book_repo, "get_by_id", return_value=book), \
             patch.object(svc.member_repo, "get_by_id", return_value=None):
            with pytest.raises(NotFoundError, match="Member"):
                svc.borrow_book(book_id=1, member_id=999)

    def test_rejects_inactive_member(self, mock_session):
        book = _make_book()
        member = _make_member(is_active=False)
        svc = BorrowingService(mock_session)
        with patch.object(svc.book_repo, "get_by_id", return_value=book), \
             patch.object(svc.member_repo, "get_by_id", return_value=member):
            with pytest.raises(PreconditionFailedError, match="inactive"):
                svc.borrow_book(book_id=1, member_id=1)

    def test_rejects_duplicate_active_borrow(self, mock_session):
        book = _make_book()
        member = _make_member()
        existing = _make_borrowing()
        svc = BorrowingService(mock_session)
        with patch.object(svc.book_repo, "get_by_id", return_value=book), \
             patch.object(svc.member_repo, "get_by_id", return_value=member), \
             patch.object(svc.borrowing_repo, "find_active_borrow", return_value=existing):
            with pytest.raises(PreconditionFailedError, match="already has"):
                svc.borrow_book(book_id=1, member_id=1)

    def test_rejects_when_borrow_limit_reached(self, mock_session):
        book = _make_book()
        member = _make_member()
        svc = BorrowingService(mock_session)
        with patch.object(svc.book_repo, "get_by_id", return_value=book), \
             patch.object(svc.member_repo, "get_by_id", return_value=member), \
             patch.object(svc.borrowing_repo, "find_active_borrow", return_value=None), \
             patch.object(svc.borrowing_repo, "count_active_borrows",
                          return_value=MAX_ACTIVE_BORROWS_PER_MEMBER):
            with pytest.raises(PreconditionFailedError, match="maximum"):
                svc.borrow_book(book_id=1, member_id=1)

    def test_rejects_when_no_copies_available(self, mock_session):
        book = _make_book(available_copies=0)
        member = _make_member()
        svc = BorrowingService(mock_session)
        with patch.object(svc.book_repo, "get_by_id", return_value=book), \
             patch.object(svc.member_repo, "get_by_id", return_value=member), \
             patch.object(svc.borrowing_repo, "find_active_borrow", return_value=None), \
             patch.object(svc.borrowing_repo, "count_active_borrows", return_value=0):
            with pytest.raises(PreconditionFailedError, match="No copies"):
                svc.borrow_book(book_id=1, member_id=1)


class TestReturnBook:
    def test_successful_return(self, mock_session):
        borrowing = _make_borrowing(status=BorrowStatus.BORROWED.value)
        svc = BorrowingService(mock_session)
        with patch.object(svc.borrowing_repo, "get_by_id", return_value=borrowing), \
             patch.object(svc.borrowing_repo, "mark_returned", return_value=borrowing), \
             patch.object(svc.book_repo, "increment_available"):
            result = svc.return_book(borrowing_id=1)
            svc.book_repo.increment_available.assert_called_once()

    def test_rejects_when_borrowing_not_found(self, mock_session):
        svc = BorrowingService(mock_session)
        with patch.object(svc.borrowing_repo, "get_by_id", return_value=None):
            with pytest.raises(NotFoundError):
                svc.return_book(borrowing_id=999)

    def test_rejects_already_returned(self, mock_session):
        borrowing = _make_borrowing(
            status=BorrowStatus.RETURNED.value,
            returned_at=datetime.now(timezone.utc),
        )
        svc = BorrowingService(mock_session)
        with patch.object(svc.borrowing_repo, "get_by_id", return_value=borrowing):
            with pytest.raises(PreconditionFailedError, match="already been returned"):
                svc.return_book(borrowing_id=1)


class TestListBorrowings:
    def test_rejects_invalid_status_filter(self, mock_session):
        svc = BorrowingService(mock_session)
        with pytest.raises(ValidationError, match="Invalid status"):
            svc.list_borrowings(status="NONEXISTENT")
