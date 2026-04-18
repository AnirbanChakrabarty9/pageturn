"""FastAPI REST gateway.

Thin translation layer between HTTP and the service layer.
No business logic here — just request parsing, calling the right
service method, and formatting the response.
"""

import logging
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.db import get_session
from app.services.book_service import BookService
from app.services.borrowing_service import BorrowingService
from app.services.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    PreconditionFailedError,
    ValidationError,
)
from app.services.member_service import MemberService

logger = logging.getLogger(__name__)

# FastAPI REST gateway wrapping the service layer
app = FastAPI(title="PageTurn", version="1.0.0")

# Allow all origins for development (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


# ---- Exception handlers ----

@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(AlreadyExistsError)
async def already_exists_handler(request: Request, exc: AlreadyExistsError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(PreconditionFailedError)
async def precondition_handler(request: Request, exc: PreconditionFailedError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(ValidationError)
async def validation_handler(request: Request, exc: ValidationError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# ---- Request / Response schemas ----

class CreateBookRequest(BaseModel):
    title: str
    author: str
    isbn: str = ""
    publisher: str = ""
    total_copies: int = 1


class UpdateBookRequest(BaseModel):
    title: str = ""
    author: str = ""
    isbn: str = ""
    publisher: str = ""
    total_copies: int = 0


class BookResponse(BaseModel):
    id: int
    title: str
    author: str
    isbn: str | None
    publisher: str | None
    total_copies: int
    available_copies: int
    created_at: datetime
    updated_at: datetime


class CreateMemberRequest(BaseModel):
    name: str
    email: str
    phone: str = ""


class UpdateMemberRequest(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    is_active: bool | None = None


class MemberResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class BorrowBookRequest(BaseModel):
    book_id: int
    member_id: int


class ReturnBookRequest(BaseModel):
    borrowing_id: int


class BorrowingResponse(BaseModel):
    id: int
    book_id: int
    member_id: int
    status: str
    borrowed_at: datetime
    due_date: datetime
    returned_at: datetime | None
    book: BookResponse | None = None
    member: MemberResponse | None = None


# ---- Conversion helpers ----

def _book_response(book) -> BookResponse:
    """Convert a Book model to the API response schema."""
    return BookResponse(
        id=book.id,
        title=book.title,
        author=book.author,
        isbn=book.isbn,
        publisher=book.publisher,
        total_copies=book.total_copies,
        available_copies=book.available_copies,
        created_at=book.created_at,
        updated_at=book.updated_at,
    )


def _member_response(member) -> MemberResponse:
    """Convert a Member model to the API response schema."""
    return MemberResponse(
        id=member.id,
        name=member.name,
        email=member.email,
        phone=member.phone,
        is_active=member.is_active,
        created_at=member.created_at,
        updated_at=member.updated_at,
    )


def _borrowing_response(borrowing) -> BorrowingResponse:
    """Convert a Borrowing model to the API response schema.

    Includes nested book and member if they were eager-loaded.
    """
    resp = BorrowingResponse(
        id=borrowing.id,
        book_id=borrowing.book_id,
        member_id=borrowing.member_id,
        status=borrowing.status,
        borrowed_at=borrowing.borrowed_at,
        due_date=borrowing.due_date,
        returned_at=borrowing.returned_at,
    )
    # Optionally include related objects if available
    if borrowing.book:
        resp.book = _book_response(borrowing.book)
    if borrowing.member:
        resp.member = _member_response(borrowing.member)
    return resp


# ============================================================
# Book endpoints
# ============================================================

@app.post("/api/books", response_model=BookResponse, status_code=201)
def create_book(req: CreateBookRequest):
    """Create a new book."""
    with get_session() as session:
        svc = BookService(session)
        book = svc.create_book(
            title=req.title,
            author=req.author,
            isbn=req.isbn,
            publisher=req.publisher,
            total_copies=req.total_copies,
        )
        return _book_response(book)


@app.put("/api/books/{book_id}", response_model=BookResponse)
def update_book(book_id: int, req: UpdateBookRequest):
    """Update a book by ID. Partial updates are supported."""
    with get_session() as session:
        svc = BookService(session)
        book = svc.update_book(
            book_id=book_id,
            title=req.title,
            author=req.author,
            isbn=req.isbn,
            publisher=req.publisher,
            total_copies=req.total_copies,
        )
        return _book_response(book)


@app.get("/api/books/{book_id}", response_model=BookResponse)
def get_book(book_id: int):
    """Get a book by ID."""
    with get_session() as session:
        svc = BookService(session)
        book = svc.get_book(book_id)
        return _book_response(book)


@app.get("/api/books", response_model=list[BookResponse])
def list_books(
    cursor: int = Query(0, ge=0),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(""),
):
    """List books with cursor-based pagination and optional search."""
    with get_session() as session:
        svc = BookService(session)
        books = svc.list_books(cursor=cursor, page_size=page_size, search=search)
        return [_book_response(b) for b in books]


# ============================================================
# Member endpoints
# ============================================================

@app.post("/api/members", response_model=MemberResponse, status_code=201)
def create_member(req: CreateMemberRequest):
    """Create a new member."""
    with get_session() as session:
        svc = MemberService(session)
        member = svc.create_member(
            name=req.name, email=req.email, phone=req.phone
        )
        return _member_response(member)


@app.put("/api/members/{member_id}", response_model=MemberResponse)
def update_member(member_id: int, req: UpdateMemberRequest):
    """Update a member by ID. Partial updates are supported."""
    with get_session() as session:
        svc = MemberService(session)
        member = svc.update_member(
            member_id=member_id,
            name=req.name,
            email=req.email,
            phone=req.phone,
            is_active=req.is_active,
        )
        return _member_response(member)


@app.get("/api/members/{member_id}", response_model=MemberResponse)
def get_member(member_id: int):
    """Get a member by ID."""
    with get_session() as session:
        svc = MemberService(session)
        member = svc.get_member(member_id)
        return _member_response(member)


@app.get("/api/members", response_model=list[MemberResponse])
def list_members(
    cursor: int = Query(0, ge=0),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(""),
):
    """List members with cursor-based pagination and optional search."""
    with get_session() as session:
        svc = MemberService(session)
        members = svc.list_members(
            cursor=cursor, page_size=page_size, search=search
        )
        return [_member_response(m) for m in members]


# ============================================================
# Borrowing endpoints
# ============================================================

@app.post("/api/borrowings", response_model=BorrowingResponse, status_code=201)
def borrow_book(req: BorrowBookRequest):
    """Create a borrowing record (check out a book)."""
    with get_session() as session:
        svc = BorrowingService(session)
        borrowing = svc.borrow_book(
            book_id=req.book_id, member_id=req.member_id
        )
        return _borrowing_response(borrowing)


@app.post("/api/borrowings/return", response_model=BorrowingResponse)
def return_book(req: ReturnBookRequest):
    """Mark a borrowing as returned and restore inventory."""
    with get_session() as session:
        svc = BorrowingService(session)
        borrowing = svc.return_book(req.borrowing_id)
        return _borrowing_response(borrowing)


@app.get("/api/borrowings", response_model=list[BorrowingResponse])
def list_borrowings(
    cursor: int = Query(0, ge=0),
    page_size: int = Query(20, ge=1, le=100),
    member_id: int = Query(0, ge=0),
    book_id: int = Query(0, ge=0),
    status: str = Query(""),
):
    """List borrowings with optional filtering and cursor pagination."""
    with get_session() as session:
        svc = BorrowingService(session)
        borrowings = svc.list_borrowings(
            cursor=cursor,
            page_size=page_size,
            member_id=member_id if member_id else None,
            book_id=book_id if book_id else None,
            status=status,
        )
        return [_borrowing_response(b) for b in borrowings]
