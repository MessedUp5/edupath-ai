# EduPath AI Backend

FastAPI backend for the EduPath AI student performance and dropout
early warning system.

## Technology Stack

- Python 3.12
- FastAPI
- PostgreSQL 17
- SQLAlchemy
- Alembic
- uv
- Docker Compose
- pytest
- Ruff

## Prerequisites

Install Git, uv, Docker and Docker Compose.

## Local Development

Run the following commands from the repository root.

    cd backend
    uv python install 3.12
    uv sync --locked
    cp -n .env.example .env

Start PostgreSQL.

    docker compose --env-file .env -f ../compose.yaml up -d --wait

Apply database migrations.

    uv run alembic upgrade head

Start the backend.

    uv run uvicorn app.main:app --reload --port 8001

## Development URLs

- API base: http://localhost:8001/api/v1
- Swagger UI: http://localhost:8001/docs
- OpenAPI: http://localhost:8001/openapi.json
- Health: http://localhost:8001/api/v1/health
- Readiness: http://localhost:8001/api/v1/ready

## Testing

Run unit tests.

    uv run pytest -q

For database integration tests, create a dedicated test database once.

    docker compose --env-file .env -f ../compose.yaml exec -T postgres \
      psql -U edupath_user -d postgres \
      -c "CREATE DATABASE edupath_test OWNER edupath_user;"

Apply migrations to the test database.

    POSTGRES_DB=edupath_test ENVIRONMENT=testing uv run alembic upgrade head

Run the complete test suite.

    RUN_DB_TESTS=1 POSTGRES_DB=edupath_test ENVIRONMENT=testing uv run pytest -q

## Code Quality

    uv run ruff check .
    uv run ruff format --check .

## API Documentation

See [API contracts](../docs/api/README.md) and
[API examples](../docs/api/examples.md).

## Security

The provided environment configuration is intended for local development.
Never commit production credentials or real student records.
Authentication and authorization must be implemented before production use.
