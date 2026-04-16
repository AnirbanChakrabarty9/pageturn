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
    scripts/            # DB migration and seed scripts
    Dockerfile
    requirements.txt
  frontend/
    src/                # Next.js application
    Dockerfile
    package.json
  docker-compose.yml
  .env.example
  README.md
```

## Database Schema

TODO

## API Documentation

TODO

## Running Tests

### Backend
```bash
docker-compose exec backend pytest -v
```

### Frontend
```bash
docker-compose exec frontend npm test
```

## Environment Variables

See [.env.example](.env.example) for all required configuration.
