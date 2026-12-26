# EduPath AI

**An explainable machine-learning early warning system for student academic performance and dropout risk.**

EduPath AI is a university group project developing a system to help educators explore academic progress, identify students at risk of dropping out, and support timely academic interventions.

The project combines academic performance prediction, dropout-risk classification, student clustering, explainable outputs, and dashboard analytics.

> **Development status:** The FastAPI backend and all 18 planned REST API operations are implemented. Current predictions, clusters, and explanations are simulated using mock ML providers. Frontend integration and trained-model integration are still in progress.

## Features

- **Student management:** Create, browse, update, and deactivate student profiles.
- **Academic records:** Store semester-based academic information.
- **Academic performance prediction:** Predict academic risk levels and pass rates.
- **Dropout risk classification:** Estimate dropout probability and student outcomes.
- **Explainability:** Retrieve feature contribution explanations.
- **Student clustering:** Explore student groups and cluster distributions.
- **Dashboard analytics:** Visualize student statistics, predictions, and risk distributions.

Prediction and clustering features currently use simulated outputs.

## Technology Stack

| Component | Technologies |
| --- | --- |
| Backend | Python 3.12, FastAPI, Pydantic |
| Database | PostgreSQL 17, SQLAlchemy, Alembic |
| Machine learning | Provider-based inference architecture; mock implementations |
| Frontend | React-based dashboard (integration pending) |
| Development | uv, Docker Compose, pytest, Ruff, GitHub Actions |

## Getting Started

### Prerequisites

Install Git, uv, Docker Engine/Desktop, Docker Compose v2, and a Bash-compatible terminal.

### Clone the repository

```bash
git clone https://github.com/MessedUp5/edupath-ai.git
cd edupath-ai/backend
```

### Start the backend

```bash
./scripts/dev_setup.sh
./scripts/dev_seed.sh
./scripts/dev_run.sh
```

These commands install dependencies, start PostgreSQL, apply database migrations, initialize mock ML models, populate synthetic data, and start the FastAPI server.

### Development URLs

| Resource | URL |
| --- | --- |
| API Base URL | http://localhost:8001/api/v1 |
| Swagger UI | http://localhost:8001/docs |
| OpenAPI Specification | http://localhost:8001/openapi.json |
| Health Check | http://localhost:8001/api/v1/health |

For Vite frontend integration:

```dotenv
VITE_API_BASE_URL=http://localhost:8001/api/v1
```

## Synthetic Demo Data

The default demo contains:

| Data | Count |
| --- | ---: |
| Students | 100 |
| Academic records | 200 |
| Academic predictions | 100 |
| Dropout predictions | 100 |
| Cluster assignments | 100 |
| Mock models | 3 |

Demo seeding is repeatable and avoids duplicating matching records.

## Testing

Run the live smoke test while the backend is running:

```bash
cd backend
uv run python -m scripts.smoke_test
```

Run code quality checks:

```bash
uv run ruff check .
uv run ruff format --check .
```

The independent backend milestone passed **802 automated tests** and **45 live HTTP smoke checks**.

## Documentation

- [Backend Development Guide](backend/README.md)
- [API Documentation](docs/api/README.md)
- [Frontend Integration Guide](docs/api/frontend-integration.md)
- [Request and Response Examples](docs/api/examples.md)
- [JSON Schemas](docs/api/schemas/)
- [ML Infrastructure](backend/app/ml/README.md)

## Development Roadmap

- [x] FastAPI backend and PostgreSQL infrastructure
- [x] Student and academic record management
- [x] Prediction persistence and APIs
- [x] Dashboard and clustering APIs
- [x] Mock ML inference and synthetic demo data
- [x] Automated backend testing
- [ ] Trained ML model integration
- [ ] Genuine SHAP explanations
- [ ] Complete frontend integration
- [ ] Final end-to-end testing and evaluation

## Security and Limitations

EduPath AI is currently a development prototype. Authentication and authorization are not implemented.

Do not enter real student personal information or publicly deploy the unauthenticated backend.

Mock predictions and explanations are simulations and must not be used for real academic assessment or decisions.

## Team

EduPath AI is developed by a five-member university team responsible for data engineering, academic performance modelling, dropout modelling and explainability, backend integration, and frontend development.