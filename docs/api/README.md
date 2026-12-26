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

Health, readiness, student management and academic record endpoints
are implemented. Prediction, clustering and dashboard endpoints remain
planned. See Backend Implementation Status for details.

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

The standard application error response contains:

- code: machine-readable error identifier
- message: human-readable error description
- details: optional field-level error information as an array

Custom exception handlers are implemented and registered with FastAPI.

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

## Backend Implementation Status

### Implemented endpoints

| Method | Endpoint | Status |
|---|---|---|
| GET | /health | Implemented |
| GET | /ready | Implemented |
| GET | /students | Implemented |
| POST | /students | Implemented |
| GET | /students/{student_id} | Implemented |
| PATCH | /students/{student_id} | Implemented |
| DELETE | /students/{student_id} | Implemented |
| GET | /students/{student_id}/academic-records | Implemented |
| POST | /students/{student_id}/academic-records | Implemented |
| PATCH | /academic-records/{record_id} | Implemented |

All endpoints use the /api/v1 prefix.

### Student management behaviour

- Student codes must be unique.
- Student listing supports page, page_size and is_active.
- Omitting is_active returns both active and inactive students.
- DELETE deactivates a student without removing historical records.
- Repeated deactivation is supported.
- Students can be reactivated through PATCH with is_active set to true.
- Omitted update fields remain unchanged.

### Academic record behaviour

- Each student can have one record per academic year and semester.
- Academic records are returned in chronological order.
- Updating metrics replaces the entire metrics object.
- Academic records remain accessible for inactive students.
- Academic metrics are provisional until ML feature contracts are finalized.

### Application error codes

| HTTP status | Error code |
|---|---|
| 404 | STUDENT_NOT_FOUND |
| 404 | ACADEMIC_RECORD_NOT_FOUND |
| 409 | STUDENT_CODE_EXISTS |
| 409 | ACADEMIC_RECORD_EXISTS |
| 422 | VALIDATION_ERROR |
| 500 | INTERNAL_SERVER_ERROR |

Centralized error handlers now return the documented ErrorResponse
structure for application errors and request validation failures.
The readiness endpoint retains its dedicated readiness response.

### Pending implementation

- Academic performance prediction
- Dropout risk prediction
- Prediction history and explanations
- Student clustering
- Dashboard analytics
- Actual trained ML model integration

### Development limitations

Authentication and authorization are not yet implemented.
Use synthetic or anonymized data only.
Do not publicly deploy these endpoints with real student information.

## ML Inference Implementation Status

The backend now includes internal mock inference providers.

| Capability | Status |
|---|---|
| Academic performance inference | Implemented (mock) |
| Dropout risk inference | Implemented (mock) |
| Feature contribution explanations | Implemented (mock) |
| Individual cluster assignment | Implemented (mock) |
| Provider configuration and selection | Implemented |
| Prediction persistence | Pending |
| Public prediction endpoints | Pending |
| Dashboard aggregation | Pending |
| Cluster distribution and membership APIs | Pending |
| Trained model integration | Pending |

The existing public API contracts remain unchanged.

Frontend development can continue using the documented
example responses and exported JSON schemas.

When prediction endpoints become available, mock predictions
will be identified by model.is_mock=true.

Mock explanations use method=mock and must not be presented
as genuine SHAP explanations.

The frontend must visibly distinguish simulated results
from actual trained model outputs.

Provider availability errors:

- ML_PROVIDER_UNAVAILABLE: HTTP 503.
- MOCK_PROVIDER_DISABLED: HTTP 503.

No mock results should be used for actual student assessment
or intervention decisions.

## Prediction API Implementation Status

The academic and dropout prediction APIs, prediction history,
individual prediction retrieval, and explanation retrieval
are implemented.

| Method | Endpoint | Status |
| --- | --- | --- |
| POST | /predictions/academic | Implemented |
| POST | /predictions/dropout | Implemented |
| GET | /students/{student_id}/predictions | Implemented |
| GET | /predictions/{prediction_id} | Implemented |
| GET | /predictions/{prediction_id}/explanation | Implemented |
| GET | /dashboard/summary | Pending |
| GET | /clusters | Pending |
| GET | /clusters/{cluster_id}/students | Pending |

### Prediction Generation

- Both prediction endpoints return HTTP 201.
- Predictions require an existing active student.
- Input features, model metadata, results, and available
  explanations are persisted in PostgreSQL.
- Each successful request creates a new prediction record.
- Repeated requests are not idempotent.
- Model registration and prediction persistence are transactional.
- Failed inference or persistence rolls back the transaction.
- Mock predictions are explicitly identified by model.is_mock.
- Non-finite numeric feature values are rejected with HTTP 422.

### Prediction History

The student prediction history endpoint supports:

| Parameter | Default | Description |
| --- | --- | --- |
| page | 1 | Requested page |
| page_size | 20 | Records per page, maximum 100 |
| model_type | None | academic, dropout, or clustering |

Example:

    GET /api/v1/students/{student_id}/predictions?page=1&page_size=20&model_type=academic

Predictions are returned newest first, with a deterministic
secondary ordering by prediction ID.

Historical predictions remain accessible for inactive students
and inactive ML models.

Retrieval does not execute inference and remains available
when ML providers are unavailable.

### Prediction Explanations

Explanations are retrieved from the original stored prediction.

The response includes:

- Prediction ID.
- Mock status.
- Explanation method.
- Output label and output space.
- Baseline value.
- Signed feature contributions.

Mock explanations must not be presented as genuine SHAP output.

The frontend should check explanation_available before
requesting a prediction explanation.

### Prediction Error Codes

| HTTP Status | Error Code | Meaning |
| --- | --- | --- |
| 400 | STUDENT_INACTIVE | Student is inactive |
| 404 | STUDENT_NOT_FOUND | Student does not exist |
| 404 | PREDICTION_NOT_FOUND | Prediction does not exist |
| 404 | EXPLANATION_NOT_FOUND | No stored explanation |
| 422 | VALIDATION_ERROR | Invalid request |
| 500 | INTERNAL_SERVER_ERROR | Unexpected backend failure |
| 503 | ML_MODEL_INACTIVE | Model is inactive |
| 503 | ML_PROVIDER_UNAVAILABLE | Real provider unavailable |
| 503 | MOCK_PROVIDER_DISABLED | Mock inference disabled |

### Clustering Persistence

Internal clustering inference and assignment persistence are
implemented using the existing prediction infrastructure.

Clustering assignments preserve model metadata, input
features, cluster ID, label, description, and characteristics.

There is currently no public clustering generation endpoint.

Dashboard and cluster distribution endpoints will consume
persisted assignments in the next implementation phase.

### Current Limitations

- Academic, dropout, and clustering inference use mock providers.
- Mock results are not suitable for real student assessments.
- Trained model feature validation is pending.
- Genuine SHAP integration is pending.
- Authentication and authorization are not yet implemented.
- Only synthetic or appropriately anonymized development
  data should be used.

## Dashboard and clustering implementation

All 18 originally planned public API operations are now implemented.

### Dashboard endpoints

| Method | Endpoint | Status |
|---|---|---|
| GET | /dashboard/summary | Implemented |
| GET | /clusters | Implemented |
| GET | /clusters/{cluster_id}/students | Implemented |

### Dashboard aggregation rules

The dashboard summary includes:

- Total, active and inactive student counts.
- Historical prediction counts grouped by model type.
- Academic and dropout risk distributions.
- Up to 10 recent predictions.
- An indicator showing whether historical mock predictions exist.
- A UTC response generation timestamp.

Risk distributions use the latest prediction of each active
student for the corresponding prediction type.

Active students without a valid prediction are classified
as unassessed.

Inactive students are excluded from risk distributions,
but their historical predictions remain accessible.

Dashboard queries do not execute ML inference or create
new database records.

### Clustering aggregation rules

Cluster distribution and membership are calculated using
the currently configured clustering provider's registered
model name and version.

- Only active students are included.
- Only the latest assignment per student within the
  selected model is counted.
- Assignments from different model versions are not combined.
- Cluster definitions are supplied by the provider.
- Empty clusters are returned with zero student counts.
- Unknown or malformed stored cluster assignments are excluded.
- Membership results use the standard pagination contract.

Cluster IDs are model-specific and must not be treated
as globally meaningful identifiers.

The total_students field represents students assigned to
valid clusters in the selected model, not the total number
of students in the database.

### Cluster membership pagination

Supported query parameters:

| Parameter | Default | Constraints |
|---|---|---|
| page | 1 | Minimum 1 |
| page_size | 20 | Between 1 and 100 |

Example request:

    GET /api/v1/clusters/0/students?page=1&page_size=20

### Clustering error codes

| HTTP status | Error code | Meaning |
|---|---|---|
| 404 | CLUSTER_NOT_FOUND | Cluster does not exist |
| 422 | VALIDATION_ERROR | Invalid path or query parameters |
| 503 | CLUSTERING_MODEL_NOT_REGISTERED | Model initialization required |
| 503 | CLUSTERING_MODEL_METADATA_MISMATCH | Incompatible model metadata |
| 503 | INVALID_CLUSTER_DEFINITIONS | Missing or duplicate cluster definitions |
| 503 | ML_MODEL_INACTIVE | Registered model is inactive |
| 503 | ML_PROVIDER_UNAVAILABLE | Configured provider is unavailable |
| 503 | MOCK_PROVIDER_DISABLED | Mock providers are disabled in production |

### Initialization requirements

A fresh database can serve dashboard summaries immediately.

Clustering endpoints require the configured clustering
model to be registered explicitly.

Until initialization occurs, clustering endpoints return
HTTP 503 with CLUSTERING_MODEL_NOT_REGISTERED.

GET requests never register models or generate assignments.

Clustering inference is currently available through the
internal PredictionService. An explicit demo initialization
workflow will be provided separately.

### Frontend integration notes

- All 18 planned API operations are implemented.
- Existing response schemas remain unchanged.
- Dashboard and clustering responses support empty states.
- Frontend applications should handle HTTP 503 responses.
- Mock predictions must be visibly identified as simulated.
- Cluster labels and IDs must be read from the API rather
  than hardcoded in frontend components.
- Probabilities are represented on a scale from 0 to 1.

### Verification

Backend verification includes:

- Repository integration tests.
- Service integration tests.
- HTTP API integration tests.
- Complete student lifecycle tests.
- Student deactivation and reactivation tests.
- Exact API endpoint inventory tests.
- Unique OpenAPI operation ID tests.
- Exported JSON schema compatibility tests.
- Database migration consistency checks.

### Current limitations

The application currently uses deterministic mock ML providers.

Mock predictions, explanations and cluster assignments are
not scientifically validated ML outputs.

Real model integration and dataset-specific feature mapping
remain pending.

Dashboard aggregation uses multiple database queries and
does not guarantee a single consistent snapshot during
concurrent writes.

Authentication and authorization are not yet implemented.
Only synthetic or appropriately anonymised data should be
used during development.

## Frontend development onboarding

For automated backend setup, demo data generation, React
configuration and frontend endpoint mappings, see the
[Frontend Integration Guide](frontend-integration.md).

The running backend exposes all implemented operations through
Swagger UI at http://localhost:8001/docs.
