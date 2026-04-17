# Design Notes

This document captures the thinking behind key design decisions in PageTurn. It's meant to be a living reference — not exhaustive, just enough context so anyone picking up the codebase understands the "why" behind things.

---

## Database Schema

### Core Entities

The schema has three main tables: `books`, `members`, and `borrowings`.

I kept things normalized but practical. No over-engineering for scenarios we don't need yet, but the schema shouldn't fight us when those scenarios come up.

### Books

Each row in `books` represents a unique title-author combination, not a physical copy. The `total_copies` and `available_copies` fields track inventory at the book level.

I considered a separate `book_copies` table (one row per physical copy, with its own barcode/condition tracking), which is how larger library systems work. For this scope, that felt premature — it adds complexity to every query without a clear payoff yet. If we ever need per-copy tracking (condition, location, individual barcodes), we can introduce that table later and migrate `total_copies` into a count query.

`isbn` is unique and indexed. It's the natural external identifier for a book. Titles and authors can have duplicates and typos, but ISBN is reliable. I made it optional though — not every library catalogs ISBNs, and we shouldn't block book creation over it.

`available_copies` is denormalized on purpose. Yes, we could compute it from `borrowings` every time, but that's an expensive count query on what will be the most frequent read operation ("is this book available?"). The trade-off is that we need to keep it in sync during borrow/return — which we handle in a transaction.

### Members

Straightforward. `email` is unique — it's our dedup key for members. `is_active` lets us soft-delete members without losing their borrow history. A hard delete would cascade and wipe borrowing records, which the library probably wants to keep.

`phone` is optional. Not every member will provide one, and we shouldn't force it.

### Borrowings

This is where the interesting decisions are.

Each row is a single borrow event. When a member borrows a book, we insert a row with `borrowed_at` set and `returned_at` as null. When they return it, we update `returned_at`. This means:

- Current borrows: `WHERE returned_at IS NULL`
- Borrow history: just query the full table with date filters

I added a `status` enum (`BORROWED`, `RETURNED`, `OVERDUE`) rather than deriving state purely from dates. The reasoning: while `BORROWED` vs `RETURNED` could be inferred from `returned_at`, `OVERDUE` is a business state that might trigger different behavior (notifications, fines, borrowing restrictions). Having it explicit makes queries simpler and the intent clearer.

`due_date` defaults to 14 days from borrowing. Hardcoded for now, but easy to make configurable later. Overdue detection can run as a periodic job that flips status from `BORROWED` to `OVERDUE` for rows past their due date.

### Why no fines table?

I thought about it. A `fines` table with amount, paid status, and association to borrowings would be the natural next step. But the assignment says fines are optional, and adding a table I don't use would look like padding. If I add overdue detection, fines can follow naturally.

### Constraints and Integrity

A few things worth calling out:

- **CHECK constraint on available_copies**: it can never go below 0 or above `total_copies`. This is our safety net — even if application logic has a bug, the database won't let us lend out more copies than we have.
- **Composite considerations**: I didn't add a unique constraint on `(book_id, member_id)` for borrowings because a member should be able to borrow the same book multiple times (just not concurrently — that's enforced in application logic, not schema).
- **Foreign keys with RESTRICT**: deleting a book or member that has active borrowings should fail, not silently cascade.

### Indexes

Beyond the primary keys and unique constraints (which PostgreSQL indexes automatically):

- `borrowings(member_id, returned_at)` — the most common query pattern: "what does this member currently have checked out?"
- `borrowings(book_id, returned_at)` — "who has this book right now?"
- `books(isbn)` — lookups by ISBN
- `borrowings(status)` where status is `BORROWED` or `OVERDUE` — partial index for active borrows

### Timestamps and Audit

All tables have `created_at` and `updated_at`. These are set by database defaults and triggers, not application code — one less thing to forget or get wrong.

---

## API Design

### Why gRPC

The assignment gives a choice between REST and gRPC. I went with gRPC for the backend service layer because:

1. Protobuf gives us a strict contract. Request/response shapes are defined in `.proto` files, and both client and server get generated code. No guessing about field names or types.
2. It aligns with the job description — the role explicitly mentions gRPC/Protobuf experience.
3. Error handling maps cleanly to gRPC status codes.

For the frontend (Next.js), gRPC doesn't work directly in browsers. Rather than adding an Envoy proxy for gRPC-Web, I'll add a thin REST gateway using FastAPI that translates HTTP requests into gRPC calls. This keeps the architecture clean: one source of truth (the gRPC service), and the REST layer is just a translation layer with no business logic.

### Service Structure

One service definition: `LibraryService`. I considered splitting into `BookService`, `MemberService`, and `BorrowingService`, but for this scope a single service with well-named RPCs is clearer. We can split later if any one of them grows too large.

RPCs follow a consistent pattern:
- `CreateBook`, `UpdateBook`, `GetBook`, `ListBooks`
- `CreateMember`, `UpdateMember`, `GetMember`, `ListMembers`
- `BorrowBook`, `ReturnBook`, `ListBorrowings`

### Error Handling Approach

gRPC has built-in status codes that map well to our domain:

- `NOT_FOUND` — book or member doesn't exist
- `FAILED_PRECONDITION` — book not available, member inactive, already returned
- `INVALID_ARGUMENT` — missing required fields, bad input
- `ALREADY_EXISTS` — duplicate ISBN, duplicate email

Each error includes a human-readable message explaining what went wrong. No generic "internal server error" unless something genuinely unexpected happens.

### Pagination

List endpoints use cursor-based pagination (not offset). Offset pagination breaks when records are inserted or deleted between pages. Cursor-based is more robust and performs better on large datasets — we pass the last seen `id` and a `page_size`.

---

## Project Structure

```
backend/
  protos/          → service contract (source of truth)
  generated/       → protobuf-generated code (gitignored, built at compile time)
  app/
    server.py      → gRPC server bootstrap
    services/      → business logic (one file per domain)
    models/        → SQLAlchemy models
    repositories/  → database access layer
    config.py      → env-based configuration
  tests/           → mirrors app/ structure
  scripts/         → DB setup, seed data
```

The layering is intentional:

- **protos** define the contract
- **services** contain business rules (validation, state transitions)
- **repositories** handle SQL queries
- **models** define the ORM mapping

Services don't know about gRPC. Repositories don't know about business rules. This makes each layer testable in isolation — service tests can mock the repository, and repository tests can run against a real test database.

---

## Trade-offs and Things I'd Do Differently at Scale

- **available_copies denormalization**: works fine at this scale with proper transactions. At high concurrency, I'd consider using `SELECT ... FOR UPDATE` or advisory locks on the book row during borrow operations.
- **Single service**: fine for now, but in a real microservices setup each domain (catalog, membership, lending) would likely be its own service with its own database.
- **No event sourcing**: borrow/return are simple state transitions. If we needed a full audit trail (who changed what, when, and why), event sourcing would be worth considering.
- **No caching layer**: every read hits PostgreSQL directly. For a neighborhood library this is fine. At scale, we'd put a cache in front of book availability lookups.
