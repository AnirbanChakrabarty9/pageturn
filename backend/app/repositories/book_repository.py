from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.book import Book


class BookRepository:
    """Data access layer for books."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, title: str, author: str, isbn: str | None = None,
               publisher: str | None = None, total_copies: int = 1) -> Book:
        book = Book(
            title=title,
            author=author,
            isbn=isbn or None,  # convert empty string to None
            publisher=publisher or None,
            total_copies=total_copies,
            available_copies=total_copies,
        )
        self.session.add(book)
        self.session.flush()  # get the id without committing
        return book

    def get_by_id(self, book_id: int) -> Book | None:
        return self.session.get(Book, book_id)

    def get_by_isbn(self, isbn: str) -> Book | None:
        return self.session.query(Book).filter(Book.isbn == isbn).first()

    def update(self, book: Book, **fields) -> Book:
        for key, value in fields.items():
            if hasattr(book, key) and value is not None:
                setattr(book, key, value)
        self.session.flush()
        return book

    def list_books(self, cursor: int = 0, page_size: int = 20,
                   search: str | None = None) -> list[Book]:
        query = self.session.query(Book)

        if cursor > 0:
            query = query.filter(Book.id > cursor)

        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(Book.title.ilike(pattern), Book.author.ilike(pattern))
            )

        return query.order_by(Book.id).limit(page_size).all()

    def decrement_available(self, book: Book) -> None:
        """Decrease available copies by 1. Call within a transaction."""
        book.available_copies -= 1
        self.session.flush()

    def increment_available(self, book: Book) -> None:
        """Increase available copies by 1. Call within a transaction."""
        book.available_copies += 1
        self.session.flush()
