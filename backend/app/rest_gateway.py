"""FastAPI REST gateway.

Thin translation layer between HTTP and the service layer.
No business logic here — just request parsing, calling the right
service method, and formatting the response.
"""

import logging
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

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

app = FastAPI(title="PageTurn", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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


# ---- Helper to map domain exceptions to HTTP errors ----

def _handle(func):
    """Decorator that maps service exceptions to HTTPException."""

    async def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except NotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except AlreadyExistsError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except PreconditionFailedError as e:
            raise HTTPException(status_code=422, detail=str(e))
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.exception("Unexpected error")
            raise HTTPException(status_code=500, detail="Internal server error.")

    wrapper.__name__ = func.__name__
    return wrapper


# ---- Conversion helpers ----

def _book_response(book) -> BookResponse:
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
    resp = BorrowingResponse(
        id=borrowing.id,
        book_id=borrowing.book_id,
        member_id=borrowing.member_id,
        status=borrowing.status,
        borrowed_at=borrowing.borrowed_at,
        due_date=borrowing.due_date,
        returned_at=borrowing.returned_at,
    )
    if borrowing.book:
        resp.book = _book_response(borrowing.book)
    if borrowing.member:
        resp.member = _member_response(borrowing.member)
    return resp


# ============================================================
# Book endpoints
# ============================================================

@app.post("/api/books", response_model=BookResponse, status_code=201)
@_handle
def create_book(req: CreateBookRequest):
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
@_handle
def update_book(book_id: int, req: UpdateBookRequest):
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
@_handle
def get_book(book_id: int):
    with get_session() as session:
        svc = BookService(session)
        book = svc.get_book(book_id)
        return _book_response(book)


@app.get("/api/books", response_model=list[BookResponse])
@_handle
def list_books(
    cursor: int = Query(0, ge=0),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(""),
):
    with get_session() as session:
        svc = BookService(session)
        books = svc.list_books(cursor=cursor, page_size=page_size, search=search)
        return [_book_response(b) for b in books]


# ============================================================
# Member endpoints
# ============================================================

@app.post("/api/members", response_model=MemberResponse, status_code=201)
@_handle
def create_member(req: CreateMemberRequest):
    with get_session() as session:
        svc = MemberService(session)
        member = svc.create_member(
            name=req.name, email=req.email, phone=req.phone
        )
        return _member_response(member)


@app.put("/api/members/{member_id}", response_model=MemberResponse)
@_handle
def update_member(member_id: int, req: UpdateMemberRequest):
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
@_handle
def get_member(member_id: int):
    with get_session() as session:
        svc = MemberService(session)
        member = svc.get_member(member_id)
        return _member_response(member)


@app.get("/api/members", response_model=list[MemberResponse])
@_handle
def list_members(
    cursor: int = Query(0, ge=0),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(""),
):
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
@_handle
def borrow_book(req: BorrowBookRequest):
    with get_session() as session:
        svc = BorrowingService(session)
        borrowing = svc.borrow_book(
            book_id=req.book_id, member_id=req.member_id
        )
        return _borrowing_response(borrowing)


@app.post("/api/borrowings/return", response_model=BorrowingResponse)
@_handle
def return_book(req: ReturnBookRequest):
    with get_session() as session:
        svc = BorrowingService(session)
        borrowing = svc.return_book(req.borrowing_id)
        return _borrowing_response(borrowing)


@app.get("/api/borrowings", response_model=list[BorrowingResponse])
@_handle
def list_borrowings(
    cursor: int = Query(0, ge=0),
    page_size: int = Query(20, ge=1, le=100),
    member_id: int = Query(0, ge=0),
    book_id: int = Query(0, ge=0),
    status: str = Query(""),
):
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
