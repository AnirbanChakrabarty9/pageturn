# PageTurn - Neighborhood Library Service

A simple and reliable library management service for tracking books, members, and lending operations.

## Tech Stack

- **Backend**: Python, gRPC with Protocol Buffers
- **Database**: PostgreSQL
- **Frontend**: Next.js (React)
- **Infrastructure**: Docker, Docker Compose

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- Git

## Quick Start

```bash
git clone https://github.com/AnirbanChakrabarty9/pageturn.git
cd pageturn
cp .env.example .env
docker-compose up --build
```

The frontend will be available at `http://localhost:3000`.

## Project Structure

```
pageturn/
  backend/
    protos/             # Protobuf service definitions
    app/                # Python gRPC server
    tests/              # Backend tests
    scripts/            # DB schema and seed scripts
    Dockerfile
    requirements.txt
  frontend/
    src/                # Next.js application
    Dockerfile
    package.json
  docs/
    DESIGN.md           # Schema and API design decisions
  docker-compose.yml
  .env.example
  README.md
```

## Database Schema

Three core tables: `books`, `members`, and `borrowings`. The schema uses proper foreign keys, check constraints, and partial indexes for common query patterns.

See [docs/DESIGN.md](docs/DESIGN.md) for the full rationale behind schema decisions.

Setup script: [backend/scripts/init_db.sql](backend/scripts/init_db.sql)

## API Documentation

The backend exposes a single gRPC `LibraryService` defined in [backend/protos/library.proto](backend/protos/library.proto).

**Books**: `CreateBook`, `UpdateBook`, `GetBook`, `ListBooks`
**Members**: `CreateMember`, `UpdateMember`, `GetMember`, `ListMembers`
**Borrowing**: `BorrowBook`, `ReturnBook`, `ListBorrowings`

All list endpoints use cursor-based pagination. Errors use standard gRPC status codes (`NOT_FOUND`, `FAILED_PRECONDITION`, `INVALID_ARGUMENT`, `ALREADY_EXISTS`).

A REST gateway (FastAPI) sits in front of the service layer for the Next.js frontend. See [docs/DESIGN.md](docs/DESIGN.md) for the full API design rationale.

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/books` | Create a book |
| PUT | `/api/books/:id` | Update a book |
| GET | `/api/books/:id` | Get a book |
| GET | `/api/books` | List books (supports `search`, `cursor`, `page_size`) |
| POST | `/api/members` | Create a member |
| PUT | `/api/members/:id` | Update a member |
| GET | `/api/members/:id` | Get a member |
| GET | `/api/members` | List members (supports `search`, `cursor`, `page_size`) |
| POST | `/api/borrowings` | Borrow a book |
| POST | `/api/borrowings/return` | Return a book |
| GET | `/api/borrowings` | List borrowings (supports `member_id`, `book_id`, `status` filters) |

### Build Proto Files

```bash
make proto
```

## Running Tests

```bash
# Backend unit tests
docker-compose exec backend python -m pytest tests/ -v

# With coverage
docker-compose exec backend python -m pytest tests/ -v --cov=app
```

## Services and Ports

| Service | Port | Description |
|---------|------|-------------|
| Frontend | 3000 | Next.js web application |
| REST API | 8000 | FastAPI gateway (used by frontend) |
| gRPC | 50051 | gRPC server (direct service access) |
| PostgreSQL | 5432 | Database |

## Environment Variables

See [.env.example](.env.example) for all required configuration.
