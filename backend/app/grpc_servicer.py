"""gRPC servicer that maps RPC calls to the service layer.

This file is the glue between gRPC transport and business logic.
It handles proto <-> domain translation and maps domain exceptions
to gRPC status codes.
"""

import logging

import grpc
from google.protobuf.timestamp_pb2 import Timestamp

from app.db import get_session
from app.models.borrowing import BorrowStatus as DomainBorrowStatus
from app.services.book_service import BookService
from app.services.borrowing_service import BorrowingService
from app.services.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    PreconditionFailedError,
    ValidationError,
)
from app.services.member_service import MemberService

# These are generated from library.proto — import paths depend on
# how protoc is configured. See Makefile `proto` target.
from generated import library_pb2, library_pb2_grpc

logger = logging.getLogger(__name__)


def _dt_to_timestamp(dt) -> Timestamp:
    """Convert a Python datetime to a Protobuf Timestamp.

    Returns an empty timestamp if dt is None.
    """
    ts = Timestamp()
    if dt:
        ts.FromDatetime(dt)
    return ts


def _book_to_proto(book) -> library_pb2.Book:
    return library_pb2.Book(
        id=book.id,
        title=book.title,
        author=book.author,
        isbn=book.isbn or "",
        publisher=book.publisher or "",
        total_copies=book.total_copies,
        available_copies=book.available_copies,
        created_at=_dt_to_timestamp(book.created_at),
        updated_at=_dt_to_timestamp(book.updated_at),
    )


def _member_to_proto(member) -> library_pb2.Member:
    return library_pb2.Member(
        id=member.id,
        name=member.name,
        email=member.email,
        phone=member.phone or "",
        is_active=member.is_active,
        created_at=_dt_to_timestamp(member.created_at),
        updated_at=_dt_to_timestamp(member.updated_at),
    )


def _borrow_status_to_proto(status_str: str) -> library_pb2.BorrowStatus:
    """Convert domain borrow status string to proto enum."""
    mapping = {
        DomainBorrowStatus.BORROWED.value: library_pb2.BORROW_STATUS_BORROWED,
        DomainBorrowStatus.RETURNED.value: library_pb2.BORROW_STATUS_RETURNED,
        DomainBorrowStatus.OVERDUE.value: library_pb2.BORROW_STATUS_OVERDUE,
    }
    return mapping.get(status_str, library_pb2.BORROW_STATUS_UNSPECIFIED)


def _proto_status_to_domain(proto_status) -> str:
    """Convert proto status enum to domain string."""
    mapping = {
        library_pb2.BORROW_STATUS_BORROWED: DomainBorrowStatus.BORROWED.value,
        library_pb2.BORROW_STATUS_RETURNED: DomainBorrowStatus.RETURNED.value,
        library_pb2.BORROW_STATUS_OVERDUE: DomainBorrowStatus.OVERDUE.value,
    }
    return mapping.get(proto_status, "")


def _borrowing_to_proto(borrowing) -> library_pb2.Borrowing:
    """Convert a borrowing record to proto, including related book and member if available.

    Handles optional returned_at timestamp and nested relationships.
    """
    proto = library_pb2.Borrowing(
        id=borrowing.id,
        book_id=borrowing.book_id,
        member_id=borrowing.member_id,
        status=_borrow_status_to_proto(borrowing.status),
        borrowed_at=_dt_to_timestamp(borrowing.borrowed_at),
        due_date=_dt_to_timestamp(borrowing.due_date),
    )
    # returned_at is optional; only populate if present
    if borrowing.returned_at:
        proto.returned_at.CopyFrom(_dt_to_timestamp(borrowing.returned_at))
    # Nested objects are optional (may not be eager-loaded by repo)
    if borrowing.book:
        proto.book.CopyFrom(_book_to_proto(borrowing.book))
    if borrowing.member:
        proto.member.CopyFrom(_member_to_proto(borrowing.member))
    return proto


def _handle_errors(func):
    """Decorator that maps domain exceptions to gRPC status codes.

    Keeps service exceptions transport-agnostic by translating them here.
    Logs unexpected errors for debugging.
    """

    def wrapper(self, request, context):
        try:
            return func(self, request, context)
        except NotFoundError as e:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(str(e))
            return func.__annotations__.get("return", library_pb2.Book)()
        except AlreadyExistsError as e:
            context.set_code(grpc.StatusCode.ALREADY_EXISTS)
            context.set_details(str(e))
            return func.__annotations__.get("return", library_pb2.Book)()
        except PreconditionFailedError as e:
            context.set_code(grpc.StatusCode.FAILED_PRECONDITION)
            context.set_details(str(e))
            return func.__annotations__.get("return", library_pb2.Book)()
        except ValidationError as e:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details(str(e))
            return func.__annotations__.get("return", library_pb2.Book)()
        except Exception as e:
            # Unexpected errors are logged for debugging; client sees a generic message
            logger.exception("Unexpected error in %s", func.__name__)
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details("An internal error occurred.")
            return func.__annotations__.get("return", library_pb2.Book)()

    return wrapper


class LibraryServicer(library_pb2_grpc.LibraryServiceServicer):
    """gRPC servicer implementation for the Library service.

    Each method wraps a service in a transaction, translates requests to domain objects,
    calls the service, and converts responses back to proto.
    """

    # ---- Books ----

    @_handle_errors
    def CreateBook(self, request, context) -> library_pb2.Book:
        with get_session() as session:
            svc = BookService(session)
            book = svc.create_book(
                title=request.title,
                author=request.author,
                isbn=request.isbn,
                publisher=request.publisher,
                total_copies=request.total_copies,
            )
            return _book_to_proto(book)

    @_handle_errors
    def UpdateBook(self, request, context) -> library_pb2.Book:
        with get_session() as session:
            svc = BookService(session)
            book = svc.update_book(
                book_id=request.id,
                title=request.title,
                author=request.author,
                isbn=request.isbn,
                publisher=request.publisher,
                total_copies=request.total_copies,
            )
            return _book_to_proto(book)

    @_handle_errors
    def GetBook(self, request, context) -> library_pb2.Book:
        with get_session() as session:
            svc = BookService(session)
            book = svc.get_book(request.id)
            return _book_to_proto(book)

    @_handle_errors
    def ListBooks(self, request, context) -> library_pb2.ListBooksResponse:
        with get_session() as session:
            svc = BookService(session)
            books = svc.list_books(
                cursor=request.cursor,
                page_size=request.page_size,
                search=request.search,
            )
            # next_cursor is the ID of the last item for keyset pagination
            next_cursor = books[-1].id if books else 0
            return library_pb2.ListBooksResponse(
                books=[_book_to_proto(b) for b in books],
                next_cursor=next_cursor,
            )

    # ---- Members ----

    @_handle_errors
    def CreateMember(self, request, context) -> library_pb2.Member:
        with get_session() as session:
            svc = MemberService(session)
            member = svc.create_member(
                name=request.name,
                email=request.email,
                phone=request.phone,
            )
            return _member_to_proto(member)

    @_handle_errors
    def UpdateMember(self, request, context) -> library_pb2.Member:
        with get_session() as session:
            svc = MemberService(session)
            member = svc.update_member(
                member_id=request.id,
                name=request.name,
                email=request.email,
                phone=request.phone,
                is_active=request.is_active if request.HasField("is_active") else None,
            )
            return _member_to_proto(member)

    @_handle_errors
    def GetMember(self, request, context) -> library_pb2.Member:
        with get_session() as session:
            svc = MemberService(session)
            member = svc.get_member(request.id)
            return _member_to_proto(member)

    @_handle_errors
    def ListMembers(self, request, context) -> library_pb2.ListMembersResponse:
        with get_session() as session:
            svc = MemberService(session)
            members = svc.list_members(
                cursor=request.cursor,
                page_size=request.page_size,
                search=request.search,
            )
            # next_cursor is the ID of the last item for keyset pagination
            next_cursor = members[-1].id if members else 0
            return library_pb2.ListMembersResponse(
                members=[_member_to_proto(m) for m in members],
                next_cursor=next_cursor,
            )

    # ---- Borrowings ----

    @_handle_errors
    def BorrowBook(self, request, context) -> library_pb2.Borrowing:
        with get_session() as session:
            svc = BorrowingService(session)
            borrowing = svc.borrow_book(
                book_id=request.book_id,
                member_id=request.member_id,
            )
            return _borrowing_to_proto(borrowing)

    @_handle_errors
    def ReturnBook(self, request, context) -> library_pb2.Borrowing:
        with get_session() as session:
            svc = BorrowingService(session)
            borrowing = svc.return_book(request.borrowing_id)
            return _borrowing_to_proto(borrowing)

    @_handle_errors
    def ListBorrowings(self, request, context) -> library_pb2.ListBorrowingsResponse:
        with get_session() as session:
            svc = BorrowingService(session)
            borrowings = svc.list_borrowings(
                cursor=request.cursor,
                page_size=request.page_size,
                member_id=request.member_id,
                book_id=request.book_id,
                # Convert proto status back to domain string for service layer
                status=_proto_status_to_domain(request.status),
            )
            # next_cursor is the ID of the last item for keyset pagination
            next_cursor = borrowings[-1].id if borrowings else 0
            return library_pb2.ListBorrowingsResponse(
                borrowings=[_borrowing_to_proto(b) for b in borrowings],
                next_cursor=next_cursor,
            )
