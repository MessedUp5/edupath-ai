# ML Inference Infrastructure

## Overview

The ML package provides a provider-based inference architecture
for EduPath AI.

It separates backend application logic from concrete machine
learning implementations, allowing development to proceed
independently of trained model availability.

## Package Structure

    app/ml/
    ├── __init__.py
    ├── contracts.py
    ├── interfaces.py
    ├── registry.py
    ├── README.md
    └── providers/
        ├── __init__.py
        ├── mock_utils.py
        ├── mock_academic.py
        ├── mock_dropout.py
        ├── mock_explanation.py
        └── mock_clustering.py

## Responsibilities

- contracts.py: Internal inference results and provider metadata.
- interfaces.py: Abstract interfaces for ML providers.
- registry.py: Centralized provider configuration and selection.
- providers/: Concrete inference implementations.

## Available Providers

| Provider | Model type | Version |
|---|---|---|
| Academic Performance Mock | academic | 0.1.0 |
| Dropout Risk Mock | dropout | 0.1.0 |
| Student Clustering Mock | clustering | 0.1.0 |

All current providers explicitly identify themselves as mock
implementations through their metadata.

## Configuration

Configure the provider mode through the environment:

    ML_PROVIDER=mock

Supported modes:

- mock: Deterministic simulated inference.
- real: Reserved for trained model integration.

Mock inference is available in development and testing environments.

Mock inference is disabled in production.

Selecting real mode before trained providers are integrated
raises a service-unavailable error. The application does not
silently fall back to mock predictions.

Provider configuration is cached per application process.
Restart the application after changing the configuration.

## Usage

    from app.ml.registry import get_provider_registry

    registry = get_provider_registry()

    features = {
        "curricular_units_enrolled": 6,
        "curricular_units_approved": 4,
        "curricular_units_grade": 12.5,
    }

    academic = registry.academic.predict(features)
    dropout = registry.dropout.predict(features)
    clustering = registry.clustering.predict(features)

    print(academic.model_dump_json(indent=2))
    print(dropout.model_dump_json(indent=2))
    print(clustering.model_dump_json(indent=2))

## Mock Academic Prediction

Returns a simulated pass rate and risk classification.

Temporary thresholds:

- High risk: pass rate below 0.40.
- Medium risk: pass rate from 0.40 to below 0.70.
- Low risk: pass rate of 0.70 or above.

## Mock Dropout Prediction

Returns a simulated dropout probability, risk classification
and predicted outcome class.

Supported outcome classes:

- dropout
- enrolled
- graduate

Temporary risk thresholds:

- Low risk: dropout probability below 0.30.
- Medium risk: probability from 0.30 to below 0.70.
- High risk: probability of 0.70 or above.

## Mock Explanations

Academic and dropout predictions include simulated feature
contributions compatible with the explanation API contract.

The baseline and contributions reconstruct the simulated
prediction within floating-point rounding tolerance.

All simulated explanations use method=mock.

These explanations are not genuine SHAP values.

## Mock Clustering

The clustering provider exposes three demonstration clusters
and deterministic individual cluster assignments.

Cluster identifiers, labels and characteristics are provisional.

The provider does not perform K-means clustering or discover
patterns in student data.

## Error Handling

| Error code | HTTP status |
|---|---|
| ML_PROVIDER_UNAVAILABLE | 503 |
| MOCK_PROVIDER_DISABLED | 503 |

Non-ML endpoints remain independent of provider availability.

## Testing

Run the ML-specific test suite:

    uv run pytest tests/ml/ -v

Run the complete backend test suite:

    RUN_DB_TESTS=1 POSTGRES_DB=edupath_test ENVIRONMENT=testing ML_PROVIDER=mock uv run pytest -q

Tests cover provider contracts, deterministic inference,
probability boundaries, explanation reconstruction, clustering,
configuration, dependency injection and serialization.

## Future Model Integration

The actual trained models will be integrated through concrete
implementations of the existing provider interfaces.

Integration requires agreement on:

- Final input features and data types.
- Preprocessing and missing-value handling.
- Model artifact format and loading requirements.
- Prediction targets and output interpretation.
- Model versions and risk thresholds.
- SHAP output format and output space.
- Cluster identifiers and characteristics.

The registry will be extended to select the trained providers.

## Limitations

The current providers use deterministic simulation rather
than trained machine learning algorithms.

Their predictions, explanations and cluster assignments have
no academic or statistical validity.

Use synthetic or appropriately anonymized data only.

Mock results must be clearly identified in the frontend and
must not be used for real student assessments or interventions.

Database persistence and public prediction endpoints are
implemented separately from the inference infrastructure.
