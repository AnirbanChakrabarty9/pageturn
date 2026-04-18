from sqlalchemy.orm import Session

from app.models.book import Book
from app.repositories.book_repository import BookRepository
from app.services.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    ValidationError,
)


class BookService:
    """Business logic for book operations."""

    def __init__(self, session: Session):
        self.repo = BookRepository(session)

    def create_book(
        self,
        title: str,
        author: str,
        isbn: str = "",
        publisher: str = "",
        total_copies: int = 0,
    ) -> Book:
        """Create a new book with validation.

        Title and author are required; total_copies defaults to 1.
        ISBN must be unique if provided.
        """
        if not title or not title.strip():
            raise ValidationError("Title is required.")
        if not author or not author.strip():
            raise ValidationError("Author is required.")

        # Default to 1 copy if not specified or invalid
        copies = total_copies if total_copies > 0 else 1

        # ISBN must be unique if provided
        if isbn and isbn.strip():
            existing = self.repo.get_by_isbn(isbn.strip())
            if existing:
                raise AlreadyExistsError(
                    f"A book with ISBN '{isbn}' already exists (id={existing.id})."
                )

        return self.repo.create(
            title=title.strip(),
            author=author.strip(),
            isbn=isbn.strip() if isbn else None,
            publisher=publisher.strip() if publisher else None,
            total_copies=copies,
        )

    def update_book(
        self,
        book_id: int,
        title: str = "",
        author: str = "",
        isbn: str = "",
        publisher: str = "",
        total_copies: int = 0,
    ) -> Book:
        """Update a book with optional fields.

        ISBN uniqueness is enforced even during updates (can't reassign to another book).
        total_copies can't be reduced below the number of currently borrowed copies.
        """
        book = self.repo.get_by_id(book_id)
        if not book:
            raise NotFoundError(f"Book with id {book_id} not found.")

        # If updating ISBN, check it's not taken by another book
        if isbn and isbn.strip() and isbn.strip() != book.isbn:
            existing = self.repo.get_by_isbn(isbn.strip())
            if existing and existing.id != book_id:
                raise AlreadyExistsError(
                    f"ISBN '{isbn}' is already assigned to another book (id={existing.id})."
                )

        # Only update non-empty fields (partial updates)
        fields = {}
        if title and title.strip():
            fields["title"] = title.strip()
        if author and author.strip():
            fields["author"] = author.strip()
        if isbn and isbn.strip():
            fields["isbn"] = isbn.strip()
        if publisher and publisher.strip():
            fields["publisher"] = publisher.strip()
        if total_copies > 0:
            # Can't reduce total_copies if copies are currently borrowed
            currently_borrowed = book.total_copies - book.available_copies
            if total_copies < currently_borrowed:
                raise ValidationError(
                    f"Cannot set total_copies to {total_copies}. "
                    f"{currently_borrowed} copies are currently borrowed."
                )
            fields["total_copies"] = total_copies
            # Adjust available to reflect the new total
            fields["available_copies"] = total_copies - currently_borrowed

        return self.repo.update(book, **fields)

    def get_book(self, book_id: int) -> Book:
        book = self.repo.get_by_id(book_id)
        if not book:
            raise NotFoundError(f"Book with id {book_id} not found.")
        return book

    def list_books(
        self, cursor: int = 0, page_size: int = 20, search: str = ""
    ) -> list[Book]:
        """List books with page size capped at 100 for performance."""
        # Cap page size to prevent huge query results
        size = min(page_size, 100) if page_size > 0 else 20
        return self.repo.list_books(
            cursor=cursor,
            page_size=size,
            search=search.strip() if search else None,
        )
