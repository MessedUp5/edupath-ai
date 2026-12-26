# EduPath AI — Frontend Integration Guide

## 1. Backend status

The backend is available for frontend development using
synthetic student data and deterministic mock ML providers.

The backend currently provides:

- Student management
- Academic record management
- Academic performance predictions
- Dropout risk predictions
- Simulated feature explanations
- Student clustering
- Dashboard statistics
- Pagination and standardized error responses
- Interactive OpenAPI documentation

All ML outputs are simulated until the trained models are
delivered and integrated.

## 2. Prerequisites

Install the following:

- Git
- uv Python package manager
- Docker Engine or Docker Desktop
- Docker Compose v2
- Bash-compatible terminal

Python 3.12 and backend dependencies are installed by the
development setup script.

Windows users should use WSL2 with Docker integration enabled.

## 3. Clone the repository

    git clone https://github.com/MessedUp5/edupath-ai.git
    cd edupath-ai/backend

If the repository has already been cloned, update the local
main branch instead.

## 4. Start the backend

Run the following commands from the backend directory.

    ./scripts/dev_setup.sh
    ./scripts/dev_seed.sh
    ./scripts/dev_run.sh

The setup script installs dependencies, starts PostgreSQL,
applies migrations and registers the mock ML models.

The seeding script creates the synthetic demo dataset.

The run script starts the FastAPI development server.

Keep the server running while developing the frontend.

## 5. Backend URLs

| Resource | URL |
| --- | --- |
| API base URL | http://localhost:8001/api/v1 |
| Swagger UI | http://localhost:8001/docs |
| ReDoc | http://localhost:8001/redoc |
| OpenAPI JSON | http://localhost:8001/openapi.json |
| Health | http://localhost:8001/api/v1/health |
| Readiness | http://localhost:8001/api/v1/ready |

## 6. React environment configuration

For a Vite-based frontend, configure the following
environment variable in the frontend environment file.

    VITE_API_BASE_URL=http://localhost:8001/api/v1

Access it using:

    const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

Restart the Vite development server after changing
environment variables.

The default permitted frontend origin is:

    http://localhost:5173

If the frontend uses a different origin, update CORS_ORIGINS
in backend/.env and restart the backend.

## 7. Available demo data

A fresh default demo installation contains:

| Entity | Count |
| --- | ---: |
| Synthetic students | 100 |
| Academic records | 200 |
| Academic predictions | 100 |
| Dropout predictions | 100 |
| Cluster assignments | 100 |
| Registered mock models | 3 |

Synthetic student codes follow this format:

    DEMO-000001
    DEMO-000002
    DEMO-000003

Student API routes require the student UUID, not the
human-readable student code.

Retrieve student UUIDs through the student listing endpoint.

The seeding command can be repeated without duplicating
matching records.

To generate additional students:

    ./scripts/dev_seed.sh --count 250

Reducing the requested count does not delete existing data.

## 8. Endpoint inventory

All paths below are relative to /api/v1.

### System

| Method | Endpoint |
| --- | --- |
| GET | /health |
| GET | /ready |

### Students

| Method | Endpoint |
| --- | --- |
| GET | /students |
| POST | /students |
| GET | /students/{student_id} |
| PATCH | /students/{student_id} |
| DELETE | /students/{student_id} |

### Academic records

| Method | Endpoint |
| --- | --- |
| GET | /students/{student_id}/academic-records |
| POST | /students/{student_id}/academic-records |
| PATCH | /academic-records/{record_id} |

### Predictions

| Method | Endpoint |
| --- | --- |
| POST | /predictions/academic |
| POST | /predictions/dropout |
| GET | /students/{student_id}/predictions |
| GET | /predictions/{prediction_id} |
| GET | /predictions/{prediction_id}/explanation |

### Dashboard and clustering

| Method | Endpoint |
| --- | --- |
| GET | /dashboard/summary |
| GET | /clusters |
| GET | /clusters/{cluster_id}/students |

## 9. Suggested frontend integration

| Frontend component | Backend endpoint |
| --- | --- |
| Dashboard overview | GET /dashboard/summary |
| Student table | GET /students |
| Student profile | GET /students/{student_id} |
| Academic history | GET /students/{student_id}/academic-records |
| Prediction history | GET /students/{student_id}/predictions |
| Academic prediction form | POST /predictions/academic |
| Dropout prediction form | POST /predictions/dropout |
| Prediction details | GET /predictions/{prediction_id} |
| Explanation chart | GET /predictions/{prediction_id}/explanation |
| Cluster overview | GET /clusters |
| Cluster student table | GET /clusters/{cluster_id}/students |

## 10. Pagination

Paginated endpoints return an items array and pagination
metadata.

Supported query parameters include:

- page: defaults to 1
- page_size: defaults to 20, maximum 100

Example:

    GET /students?page=1&page_size=10

Use total_items and total_pages from the pagination object
to implement pagination controls.

Academic record listings return a plain array.

## 11. Prediction requests

Both public prediction generation endpoints accept a student
UUID and a features object.

Example request body:

    {
      "student_id": "REPLACE_WITH_ACTUAL_STUDENT_UUID",
      "features": {
        "curricular_units_enrolled": 6,
        "curricular_units_approved": 4,
        "curricular_units_evaluations": 8,
        "curricular_units_grade": 14.5,
        "curricular_units_without_evaluations": 1
      }
    }

These feature names are provisional demo inputs.

The final model-specific feature contracts will be confirmed
during trained model integration.

## 12. Prediction presentation

Academic predictions include:

- risk_level
- predicted_pass_rate

Dropout predictions include:

- risk_level
- dropout_probability
- predicted_class

Probability and pass-rate values are represented on a
0-to-1 scale.

Multiply by 100 when displaying percentages.

Risk levels are low, medium and high.

Dashboard risk distributions also include unassessed students.

Use model.is_mock to identify simulated predictions.

Use explanation_available to determine whether an
explanation can be requested.

Mock explanations must not be presented as genuine SHAP
explanations.

Clustering assignments currently have no explanation.

## 13. Error handling

Standard application error responses contain:

    {
      "code": "STUDENT_NOT_FOUND",
      "message": "Human-readable error message",
      "details": []
    }

Common HTTP statuses:

| Status | Meaning |
| --- | --- |
| 200 | Successful request |
| 201 | Resource created |
| 204 | Successful operation with no response body |
| 400 | Invalid application operation |
| 404 | Resource not found |
| 409 | Resource conflict |
| 422 | Request validation failure |
| 503 | Service or model unavailable |

Do not attempt to parse a JSON body from a 204 response.

The readiness endpoint has its own status response contract.

The frontend should handle loading, empty, error and success
states.

## 14. Student deactivation

DELETE /students/{student_id} performs soft deletion.

The student remains stored in the database but is marked
inactive.

Inactive students cannot receive new predictions.

Existing academic records and prediction history are preserved.

## 15. Development verification

With the backend running and the default demo data seeded:

    cd backend
    uv run python -m scripts.smoke_test

The smoke test verifies live read endpoints, response
consistency, OpenAPI availability and frontend CORS.

## 16. Current limitations

- Authentication and authorization are not implemented.
- The backend is intended for local development.
- Do not expose it publicly or enter real student information.
- Predictions and cluster assignments are simulated.
- Mock explanations are not genuine SHAP results.
- Final ML feature mapping is pending.
- Public cluster assignment generation is not implemented.
- Recommendation logic is not provided by a backend endpoint.
- Dashboard statistics may include historical predictions.
- Demo seeding is intended for sequential execution.

## 17. Additional documentation

- [API contract](README.md)
- [Request and response examples](examples.md)
- [JSON schemas](schemas/)
- [Backend development guide](../../backend/README.md)

Use the running Swagger UI to inspect the implemented API
operations and request schemas.
