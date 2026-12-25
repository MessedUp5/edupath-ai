# EduPath AI - API Documentation

## Status

Provisional API contract for frontend and backend development.
Actual ML feature definitions and model outputs will be confirmed
during model integration.

## Base URL

Local development:

http://localhost:8001/api/v1

## Interactive API Documentation

http://localhost:8001/docs

## OpenAPI Specification

http://localhost:8001/openapi.json

## General Conventions

- RESTful HTTP endpoints.
- JSON request and response bodies.
- UUID identifiers for persisted application records.
- ISO 8601 timestamps with timezone information.
- snake_case JSON field names.
- Paginated responses for student and prediction collections.
- Student deletion uses soft deactivation.
- Prediction history is retained.
- Mock predictions must be explicitly identified.
- HTTP status codes communicate operation outcomes.

## HTTP Status Codes

| Status | Meaning |
|--------|---------|
| 200 | Successful operation |
| 201 | Resource created |
| 204 | Successful operation without response body |
| 400 | Invalid request |
| 404 | Resource not found |
| 409 | Resource conflict |
| 422 | Request validation failed |
| 500 | Internal server error |
| 503 | Service unavailable |

## Development Notes

- The frontend can be developed using mock API responses.
- Mock predictions are not actual ML predictions.
- Model-specific feature contracts remain provisional.
- Use synthetic or anonymised student data during development.
- Authentication and authorisation must be addressed before
  exposing real student data.

## Endpoint Reference

All paths below are relative to `/api/v1`.

Except for the health and readiness endpoints, these are planned
contracts. The corresponding services and routes are not yet implemented.

### Health and Readiness

| Method | Endpoint | Success |
|--------|----------|---------|
| GET | /health | 200 |
| GET | /ready | 200 |

### Student Management

| Method | Endpoint | Request | Response | Success |
|--------|----------|---------|----------|---------|
| GET | /students | Query parameters | StudentListResponse | 200 |
| POST | /students | StudentCreate | StudentResponse | 201 |
| GET | /students/{id} | None | StudentResponse | 200 |
| PATCH | /students/{id} | StudentUpdate | StudentResponse | 200 |
| DELETE | /students/{id} | None | None | 204 |

Student deletion is implemented as soft deactivation.
Historical academic records and predictions are retained.

### Academic Records

| Method | Endpoint | Request | Response | Success |
|--------|----------|---------|----------|---------|
| GET | /students/{id}/academic-records | None | AcademicRecordResponse[] | 200 |
| POST | /students/{id}/academic-records | AcademicRecordCreate | AcademicRecordResponse | 201 |
| PATCH | /academic-records/{id} | AcademicRecordUpdate | AcademicRecordResponse | 200 |

Academic year represents the year of study, not the calendar year.
Updating metrics replaces the entire metrics object.

### Predictions

| Method | Endpoint | Request | Response | Success |
|--------|----------|---------|----------|---------|
| POST | /predictions/academic | PredictionRequest | AcademicPredictionResponse | 201 |
| POST | /predictions/dropout | PredictionRequest | DropoutPredictionResponse | 201 |
| GET | /students/{id}/predictions | Query parameters | PredictionListResponse | 200 |
| GET | /predictions/{id} | None | PredictionResponse | 200 |
| GET | /predictions/{id}/explanation | None | PredictionExplanationResponse | 200 |

Prediction history is ordered from newest to oldest.

### Analytics and Clustering

| Method | Endpoint | Response | Success |
|--------|----------|----------|---------|
| GET | /dashboard/summary | DashboardSummaryResponse | 200 |
| GET | /clusters | ClusterDistributionResponse | 200 |
| GET | /clusters/{id}/students | StudentListResponse | 200 |

Cluster membership uses the selected clustering model version.
Cluster identifiers are not globally unique across model versions.

## Pagination

Supported by student collections, prediction history and
cluster membership collections.

| Parameter | Default | Constraints |
|-----------|---------|-------------|
| page | 1 | Minimum 1 |
| page_size | 20 | Between 1 and 100 |

Example:

GET /api/v1/students?page=1&page_size=20

Response collections contain:

- items
- pagination.page
- pagination.page_size
- pagination.total_items
- pagination.total_pages

Empty collections return an empty items array.

## Prediction Conventions

- Probabilities and pass rates are represented between 0 and 1.
- Risk levels are low, medium and high.
- Proposed dropout classes are dropout, enrolled and graduate.
- Every prediction identifies its model and model version.
- model.is_mock indicates simulated inference.
- explanation_available indicates whether an explanation exists.
- Feature names and model-specific inputs remain provisional.
- Academic prediction targets and risk thresholds require confirmation.

## Explanation Conventions

- method identifies shap or mock explanations.
- output_label identifies the model output being explained.
- output_space identifies probability, log_odds or raw output.
- base_value represents the explanation baseline.
- Each feature contains its name, value and signed contribution.
- Contributions must be interpreted using the specified output space.
- Mock explanations must not be presented as actual SHAP results.

## Dashboard Conventions

- Student statistics distinguish active and inactive students.
- Risk distributions use the latest prediction per active student.
- Academic and dropout risk distributions are calculated separately.
- Students without predictions are counted as unassessed.
- Prediction statistics count historical prediction records.
- includes_mock_predictions identifies summaries containing mock data.

## Error Handling

The planned standard error response contains:

- code: machine-readable error identifier
- message: human-readable error description
- details: optional field-level error information as an array

Custom exception handlers will be implemented with the service layer.
Until then, existing FastAPI endpoints may return the default
FastAPI error response format.

## Frontend Integration

The frontend development server is expected to run at:

http://localhost:5173

Configure the frontend API base URL using:

VITE_API_BASE_URL=http://localhost:8001/api/v1

Use the examples in examples.md for frontend development.
Machine-readable Pydantic JSON schemas are available in schemas/.

The frontend should handle loading, empty, success and error states.

Do not use real student personal information during development.
Simulated predictions must be visibly identified in the UI.
