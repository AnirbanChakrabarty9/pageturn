-- PageTurn: Database Schema
-- Run this against a fresh PostgreSQL database to set up all tables.

BEGIN;

-- Status enum for borrowing records
CREATE TYPE borrow_status AS ENUM ('BORROWED', 'RETURNED', 'OVERDUE');

-- ============================================================
-- Books
-- ============================================================
CREATE TABLE books (
    id          BIGSERIAL PRIMARY KEY,
    title       VARCHAR(500)    NOT NULL,
    author      VARCHAR(300)    NOT NULL,
    isbn        VARCHAR(13)     UNIQUE,
    publisher   VARCHAR(300),
    total_copies    INT NOT NULL DEFAULT 1,
    available_copies INT NOT NULL DEFAULT 1,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT positive_total CHECK (total_copies > 0),
    CONSTRAINT available_within_bounds CHECK (
        available_copies >= 0 AND available_copies <= total_copies
    )
);

-- ============================================================
-- Members
-- ============================================================
CREATE TABLE members (
    id          BIGSERIAL PRIMARY KEY,
    name        VARCHAR(200)    NOT NULL,
    email       VARCHAR(254)    NOT NULL UNIQUE,
    phone       VARCHAR(20),
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- Borrowings
-- ============================================================
CREATE TABLE borrowings (
    id          BIGSERIAL PRIMARY KEY,
    book_id     BIGINT NOT NULL REFERENCES books(id) ON DELETE RESTRICT,
    member_id   BIGINT NOT NULL REFERENCES members(id) ON DELETE RESTRICT,
    status      borrow_status NOT NULL DEFAULT 'BORROWED',
    borrowed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    due_date    TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '14 days'),
    returned_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT return_after_borrow CHECK (
        returned_at IS NULL OR returned_at >= borrowed_at
    )
);

-- ============================================================
-- Indexes
-- ============================================================

-- "What does this member currently have out?"
CREATE INDEX idx_borrowings_member_active ON borrowings (member_id, returned_at)
    WHERE returned_at IS NULL;

-- "Who has this book right now?"
CREATE INDEX idx_borrowings_book_active ON borrowings (book_id, returned_at)
    WHERE returned_at IS NULL;

-- Quick lookup by ISBN
CREATE INDEX idx_books_isbn ON books (isbn)
    WHERE isbn IS NOT NULL;

-- Find all overdue borrowings
CREATE INDEX idx_borrowings_overdue ON borrowings (status, due_date)
    WHERE status = 'OVERDUE';

-- ============================================================
-- Auto-update timestamps
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_books_updated_at
    BEFORE UPDATE ON books
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_members_updated_at
    BEFORE UPDATE ON members
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_borrowings_updated_at
    BEFORE UPDATE ON borrowings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

COMMIT;
