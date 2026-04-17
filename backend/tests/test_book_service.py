"""Tests for BookService business logic."""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone

from app.models.book import Book
from app.services.book_service import BookService
from app.services.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    ValidationError,
)


def _make_book(**overrides) -> Book:
    defaults = dict(
        id=1,
        title="Clean Code",
        author="Robert Martin",
        isbn="9780132350884",
        publisher="Prentice Hall",
        total_copies=3,
        available_copies=3,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    book = MagicMock(spec=Book)
    for k, v in defaults.items():
        setattr(book, k, v)
    return book


class TestCreateBook:
    def test_creates_book_with_valid_input(self, mock_session):
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_isbn", return_value=None), \
             patch.object(svc.repo, "create", return_value=_make_book()):
            book = svc.create_book(
                title="Clean Code", author="Robert Martin",
                isbn="9780132350884", total_copies=3,
            )
            assert book.title == "Clean Code"
            svc.repo.create.assert_called_once()

    def test_rejects_empty_title(self, mock_session):
        svc = BookService(mock_session)
        with pytest.raises(ValidationError, match="Title is required"):
            svc.create_book(title="", author="Someone")

    def test_rejects_empty_author(self, mock_session):
        svc = BookService(mock_session)
        with pytest.raises(ValidationError, match="Author is required"):
            svc.create_book(title="Some Book", author="")

    def test_rejects_duplicate_isbn(self, mock_session):
        existing = _make_book(id=99)
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_isbn", return_value=existing):
            with pytest.raises(AlreadyExistsError, match="already exists"):
                svc.create_book(
                    title="Another Book", author="Author",
                    isbn="9780132350884",
                )

    def test_defaults_to_one_copy_when_zero_given(self, mock_session):
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_isbn", return_value=None), \
             patch.object(svc.repo, "create", return_value=_make_book(total_copies=1)):
            svc.create_book(title="Book", author="Author", total_copies=0)
            call_kwargs = svc.repo.create.call_args
            assert call_kwargs[1]["total_copies"] == 1 or call_kwargs.kwargs["total_copies"] == 1


class TestGetBook:
    def test_returns_book_when_found(self, mock_session):
        book = _make_book()
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=book):
            result = svc.get_book(1)
            assert result.id == 1

    def test_raises_not_found(self, mock_session):
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=None):
            with pytest.raises(NotFoundError, match="not found"):
                svc.get_book(999)


class TestUpdateBook:
    def test_updates_title(self, mock_session):
        book = _make_book()
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=book), \
             patch.object(svc.repo, "update", return_value=book):
            svc.update_book(book_id=1, title="New Title")
            svc.repo.update.assert_called_once()

    def test_rejects_reducing_copies_below_borrowed(self, mock_session):
        # 3 total, 1 available = 2 borrowed. Can't set total to 1.
        book = _make_book(total_copies=3, available_copies=1)
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=book):
            with pytest.raises(ValidationError, match="Cannot set total_copies"):
                svc.update_book(book_id=1, total_copies=1)

    def test_raises_not_found_on_missing_book(self, mock_session):
        svc = BookService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=None):
            with pytest.raises(NotFoundError):
                svc.update_book(book_id=999, title="Nope")
