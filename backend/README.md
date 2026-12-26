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

## ML Inference Infrastructure

The backend includes a provider-based ML inference layer
with deterministic mock implementations for:

- Academic performance prediction.
- Dropout risk classification.
- Feature contribution explanations.
- Student clustering.

The provider registry separates application services from
concrete ML implementations.

Configure mock inference using:

    ML_PROVIDER=mock

Mock inference is restricted to development and testing.
Real provider selection remains unavailable until trained
models are integrated.

See [ML Infrastructure Documentation](app/ml/README.md)
for configuration, usage, testing and integration requirements.

Run the ML-specific tests:

    uv run pytest tests/ml/ -v

The inference infrastructure is implemented internally.
Public prediction endpoints and database persistence
remain pending.

All mock results are simulated and must not be used
for actual student assessments.

## Prediction Persistence and REST APIs

The backend supports transactional prediction generation,
historical prediction retrieval, and stored explanations.

### Implemented Prediction Endpoints

| Method | Endpoint |
| --- | --- |
| POST | /api/v1/predictions/academic |
| POST | /api/v1/predictions/dropout |
| GET | /api/v1/students/{student_id}/predictions |
| GET | /api/v1/predictions/{prediction_id} |
| GET | /api/v1/predictions/{prediction_id}/explanation |

### Prediction Architecture

- app/repositories/ml_model.py: model metadata registration.
- app/repositories/prediction.py: prediction persistence and queries.
- app/services/prediction.py: inference orchestration.
- app/services/prediction_query.py: provider-independent retrieval.
- app/services/prediction_mapper.py: shared response mapping.
- app/core/json_validation.py: finite JSON number validation.
- app/api/v1/predictions.py: prediction REST endpoints.

The existing PostgreSQL schema supports academic, dropout,
and clustering predictions without additional migrations.

Clustering generation is currently an internal service operation.

### Verification

At completion of the prediction implementation phase:

- 540 automated tests passed.
- 71 prediction API integration tests passed.
- 33 API contract tests passed.
- All 17 exported API schemas remained unchanged.
- Ruff linting and formatting checks passed.
- Alembic reported no schema drift.
- Integration tests left the isolated test database empty.

### Remaining Implementation

- Dashboard statistics and aggregation.
- Cluster distribution and student membership APIs.
- Synthetic demonstration data generation.
- Frontend integration and handover.
- Trained ML model integration.
- Genuine SHAP explanations.
- Authentication and authorization.

## Dashboard and clustering APIs

The backend implements all 18 originally planned public
API operations.

Dashboard and clustering endpoints:

    GET /api/v1/dashboard/summary
    GET /api/v1/clusters
    GET /api/v1/clusters/{cluster_id}/students

The dashboard aggregates student statistics, prediction
history and current academic and dropout risk distributions.

Clustering queries expose provider-defined student groups
and paginated membership lists.

Both query services are read-only and do not execute
new predictions.

### Fresh database behaviour

The dashboard returns zero counts when the database is empty.

Clustering endpoints return HTTP 503 until the configured
clustering model has been registered.

An explicit demo initialization workflow will provide
synthetic students, academic records, predictions and
cluster assignments.

### Backend verification

The dashboard and clustering implementation was verified
with 682 passing tests, including cross-service lifecycle
tests and API contract compatibility checks.

Run the complete test suite from the backend directory:

    RUN_DB_TESTS=1 \
    POSTGRES_DB=edupath_test \
    ENVIRONMENT=testing \
    ML_PROVIDER=mock \
    uv run pytest -q

Verify formatting and linting:

    uv run ruff check .
    uv run ruff format --check .

Verify database schema consistency:

    uv run alembic check

The current implementation uses mock ML providers.
Actual trained model integration remains pending.

See ../docs/api/README.md for the API contract and
detailed endpoint behaviour.

## Automated development quick start

The following scripts simplify local backend development.

From the backend directory:

    ./scripts/dev_setup.sh
    ./scripts/dev_seed.sh
    ./scripts/dev_run.sh

### Development scripts

| Script | Purpose |
| --- | --- |
| scripts/dev_setup.sh | Install dependencies, start PostgreSQL, apply migrations and initialize mock models |
| scripts/dev_seed.sh | Generate synthetic students, academic records and mock predictions |
| scripts/dev_run.sh | Start the local FastAPI development server |

The default backend address is http://localhost:8001.

The default PostgreSQL host port is 15432.

The setup script preserves existing environment files and
database volumes.

### Demo data

The default demo dataset contains 100 students, 200 academic
records, 300 predictions and three registered mock models.

The seeding workflow is repeatable and non-destructive.

Available arguments:

    ./scripts/dev_seed.sh --help

Example:

    ./scripts/dev_seed.sh --count 250 --seed 42 --semesters 2

### Alternative backend port

If port 8001 is occupied:

    BACKEND_PORT=8002 ./scripts/dev_run.sh

Update the frontend API base URL accordingly.

### Live smoke testing

With the development server running:

    uv run python -m scripts.smoke_test

For a different backend port:

    uv run python -m scripts.smoke_test \
        --base-url http://127.0.0.1:8002

The smoke test expects a populated default demo dataset.

### Frontend integration

See the [Frontend Integration Guide](../docs/api/frontend-integration.md)
for onboarding instructions, endpoint mappings, environment
configuration and current integration limitations.

All development predictions are simulated. Do not use them
for real student assessment or production decisions.
