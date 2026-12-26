import json

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import ProviderRegistryDependency
from app.core.config import Settings
from app.main import create_app
from app.ml.contracts import ClusterAssignment
from app.ml.registry import (
    create_provider_registry,
    get_provider_registry,
)
from app.schemas.prediction import (
    AcademicPredictionResult,
    DropoutPredictionResult,
    PredictionExplanation,
)


@pytest.fixture
def registry():
    return create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )


@pytest.fixture
def features():
    return {
        "curricular_units_enrolled": 6,
        "curricular_units_approved": 4,
        "curricular_units_grade": 12.5,
    }


@pytest.fixture
def application():
    app = create_app()

    @app.get("/test/ml/providers")
    def inspect_providers(
        providers: ProviderRegistryDependency,
    ):
        return {
            "includes_mock_providers": (providers.includes_mock_providers),
            "academic": providers.academic.metadata,
            "dropout": providers.dropout.metadata,
            "clustering": providers.clustering.metadata,
        }

    yield app

    app.dependency_overrides.clear()


def test_academic_result_schema(
    registry,
    features,
) -> None:
    inference = registry.academic.predict(features)

    result = AcademicPredictionResult.model_validate(
        inference.result.model_dump(mode="json"),
    )

    assert result == inference.result


def test_dropout_result_schema(
    registry,
    features,
) -> None:
    inference = registry.dropout.predict(features)

    result = DropoutPredictionResult.model_validate(
        inference.result.model_dump(mode="json"),
    )

    assert result == inference.result


def test_clustering_result_schema(
    registry,
    features,
) -> None:
    assignment = registry.clustering.predict(features)

    result = ClusterAssignment.model_validate(
        assignment.model_dump(mode="json"),
    )

    assert result == assignment


@pytest.mark.parametrize(
    "provider_name",
    ["academic", "dropout"],
)
def test_explanation_schema(
    registry,
    features,
    provider_name,
) -> None:
    provider = getattr(registry, provider_name)
    inference = provider.predict(features)

    assert inference.explanation is not None

    explanation = PredictionExplanation.model_validate(
        inference.explanation.model_dump(mode="json"),
    )

    assert explanation == inference.explanation
    assert explanation.method == "mock"


@pytest.mark.parametrize(
    "provider_name",
    ["academic", "dropout", "clustering"],
)
def test_json_serialization(
    registry,
    features,
    provider_name,
) -> None:
    provider = getattr(registry, provider_name)
    inference = provider.predict(features)

    payload = inference.model_dump(mode="json")

    serialized = json.dumps(
        payload,
        allow_nan=False,
    )

    assert json.loads(serialized) == payload


def test_provider_metadata_is_serializable(
    registry,
) -> None:
    for provider in (
        registry.academic,
        registry.dropout,
        registry.clustering,
    ):
        payload = provider.metadata.model_dump(
            mode="json",
        )

        assert json.loads(json.dumps(payload)) == payload
        assert payload["is_mock"] is True


def test_provider_dependency_injection(
    application,
    registry,
) -> None:
    application.dependency_overrides[get_provider_registry] = lambda: registry

    with TestClient(application) as client:
        response = client.get("/test/ml/providers")

    assert response.status_code == 200

    payload = response.json()

    assert payload["includes_mock_providers"] is True
    assert payload["academic"]["model_type"] == "academic"
    assert payload["dropout"]["model_type"] == "dropout"
    assert payload["clustering"]["model_type"] == "clustering"


@pytest.mark.parametrize(
    ("environment", "provider_mode", "error_code"),
    [
        (
            "testing",
            "real",
            "ML_PROVIDER_UNAVAILABLE",
        ),
        (
            "production",
            "mock",
            "MOCK_PROVIDER_DISABLED",
        ),
    ],
)
def test_provider_unavailable_http_response(
    application,
    environment,
    provider_mode,
    error_code,
) -> None:
    def unavailable_registry():
        return create_provider_registry(
            Settings(
                environment=environment,
                ml_provider=provider_mode,
            ),
        )

    application.dependency_overrides[get_provider_registry] = unavailable_registry

    with TestClient(application) as client:
        response = client.get("/test/ml/providers")

    assert response.status_code == 503
    assert response.json()["code"] == error_code
    assert response.json()["details"] == []


def test_health_independent_of_ml_provider(
    application,
) -> None:
    def unavailable_registry():
        return create_provider_registry(
            Settings(
                environment="testing",
                ml_provider="real",
            ),
        )

    application.dependency_overrides[get_provider_registry] = unavailable_registry

    with TestClient(application) as client:
        ml_response = client.get("/test/ml/providers")
        health_response = client.get("/api/v1/health")

    assert ml_response.status_code == 503
    assert health_response.status_code == 200
    assert health_response.json()["status"] == "ok"


def test_all_providers_accept_same_feature_input(
    registry,
    features,
) -> None:
    academic = registry.academic.predict(features)
    dropout = registry.dropout.predict(features)
    clustering = registry.clustering.predict(features)

    assert 0 <= academic.result.predicted_pass_rate <= 1
    assert 0 <= dropout.result.dropout_probability <= 1
    assert clustering in registry.clustering.get_clusters()
