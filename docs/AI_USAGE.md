# AI Usage Log

I used Microsoft Copilot as a thinking partner during this project — mostly for bouncing design ideas and validating trade-offs. Documenting it here for transparency.

Each entry below has the prompt I asked and what I actually took from the response.

---

## 1. Database Schema Design

**Prompt:**
> I'm designing a PostgreSQL schema for a small library system — books, members, borrowing/returning. Should I track available copies as a denormalized column on the books table, or compute it from the borrowings table on every read? What are the pros and cons?

**What I used:**
Confirmed my instinct to go with denormalized `available_copies`. The key argument was that availability is the most frequent read query and computing it via COUNT on borrowings every time adds unnecessary load. Trade-off is keeping it in sync during borrow/return, which I handle inside a transaction.

---

## 2. Schema Constraints and Indexes

**Prompt:**
> For a borrowings table in PostgreSQL, what's a good indexing strategy? Most queries will be "what does member X currently have checked out" and "is book Y available right now." Borrowings have a returned_at column that's NULL when active.

**What I used:**
Picked up the idea of partial indexes on `WHERE returned_at IS NULL` — I knew about partial indexes but hadn't considered them here initially. Also validated my approach of using CHECK constraints on available_copies bounds rather than relying purely on application logic.

---

## 3. Soft Delete vs Hard Delete for Members

**Prompt:**
> Library member management — if a member leaves, should I hard delete or soft delete? They might have borrowing history the library wants to keep.

**What I used:**
Went with `is_active` flag for soft delete. The response pointed out that hard delete with CASCADE would wipe borrowing records, and RESTRICT would block deletion entirely if history exists. Soft delete was the pragmatic middle ground.

---

## 4. Protobuf Service Design

**Prompt:**
> I'm defining a gRPC service for a library system. Should I have one LibraryService or split into BookService, MemberService, and BorrowingService? Also, for the Borrowing response — should I include nested Book and Member details or just return IDs and let the client make separate calls?

**What I used:**
Went with a single `LibraryService` — splitting into three felt like over-engineering for this scope. On nesting: decided to include optional `Book` and `Member` fields in the `Borrowing` message so the client can display borrow records without extra round trips. Server populates them in list/get responses.

---

## 5. Pagination Strategy for List RPCs

**Prompt:**
> Cursor-based vs offset pagination in gRPC list endpoints — what's the standard approach? My list responses need to support filtering too.

**What I used:**
Confirmed cursor-based is the better fit. Offset breaks when records are added/deleted between pages. I pass `cursor` (last seen ID) and `page_size` in each list request, and return `next_cursor` in the response. Filters (like member_id, status) are separate fields on the request message, not crammed into the cursor.

---

*Will keep updating this as the project progresses.*
