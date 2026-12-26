from dataclasses import FrozenInstanceError

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.ml.interfaces import (
    AcademicPredictionProvider,
    ClusteringProvider,
    DropoutPredictionProvider,
)
from app.ml.providers.mock_academic import MockAcademicProvider
from app.ml.providers.mock_clustering import MockClusteringProvider
from app.ml.providers.mock_dropout import MockDropoutProvider
from app.ml.registry import (
    create_provider_registry,
    get_provider_registry,
)


@pytest.fixture(autouse=True)
def clear_registry_cache():
    get_provider_registry.cache_clear()
    yield
    get_provider_registry.cache_clear()


def test_default_provider_configuration(
    monkeypatch,
) -> None:
    monkeypatch.delenv("ML_PROVIDER", raising=False)

    settings = Settings(_env_file=None)

    assert settings.ml_provider == "mock"


def test_environment_provider_configuration(
    monkeypatch,
) -> None:
    monkeypatch.setenv("ML_PROVIDER", "real")

    settings = Settings(_env_file=None)

    assert settings.ml_provider == "real"


def test_invalid_provider_configuration() -> None:
    with pytest.raises(ValidationError):
        Settings(ml_provider="invalid")


@pytest.mark.parametrize(
    "environment",
    ["development", "testing"],
)
def test_mock_registry_available(
    environment: str,
) -> None:
    registry = create_provider_registry(
        Settings(
            environment=environment,
            ml_provider="mock",
        ),
    )

    assert isinstance(
        registry.academic,
        MockAcademicProvider,
    )

    assert isinstance(
        registry.dropout,
        MockDropoutProvider,
    )

    assert isinstance(
        registry.clustering,
        MockClusteringProvider,
    )


def test_registry_provider_interfaces() -> None:
    registry = create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    assert isinstance(
        registry.academic,
        AcademicPredictionProvider,
    )

    assert isinstance(
        registry.dropout,
        DropoutPredictionProvider,
    )

    assert isinstance(
        registry.clustering,
        ClusteringProvider,
    )


def test_registry_provider_metadata() -> None:
    registry = create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    assert registry.academic.metadata.model_type == "academic"
    assert registry.dropout.metadata.model_type == "dropout"
    assert registry.clustering.metadata.model_type == "clustering"


def test_registry_detects_mock_providers() -> None:
    registry = create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    assert registry.includes_mock_providers is True


def test_registry_is_immutable() -> None:
    registry = create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    with pytest.raises(FrozenInstanceError):
        registry.academic = MockAcademicProvider()


def test_registry_is_cached(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.ml.registry.get_settings",
        lambda: Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    first = get_provider_registry()
    second = get_provider_registry()

    assert first is second


def test_registry_cache_can_be_cleared(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        "app.ml.registry.get_settings",
        lambda: Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    first = get_provider_registry()

    get_provider_registry.cache_clear()

    second = get_provider_registry()

    assert first is not second


@pytest.mark.parametrize(
    "environment",
    ["development", "testing", "production"],
)
def test_real_provider_unavailable(
    environment: str,
) -> None:
    with pytest.raises(ServiceUnavailableError) as exc:
        create_provider_registry(
            Settings(
                environment=environment,
                ml_provider="real",
            ),
        )

    assert exc.value.code == "ML_PROVIDER_UNAVAILABLE"
    assert exc.value.status_code == 503


def test_mock_provider_disabled_in_production() -> None:
    with pytest.raises(ServiceUnavailableError) as exc:
        create_provider_registry(
            Settings(
                environment="production",
                ml_provider="mock",
            ),
        )

    assert exc.value.code == "MOCK_PROVIDER_DISABLED"
    assert exc.value.status_code == 503


def test_academic_inference_through_registry() -> None:
    registry = create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    inference = registry.academic.predict(
        {"grade": 12.5},
    )

    assert 0 <= inference.result.predicted_pass_rate <= 1
    assert inference.explanation is not None


def test_dropout_inference_through_registry() -> None:
    registry = create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    inference = registry.dropout.predict(
        {"grade": 12.5},
    )

    assert 0 <= inference.result.dropout_probability <= 1
    assert inference.explanation is not None


def test_clustering_inference_through_registry() -> None:
    registry = create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )

    assignment = registry.clustering.predict(
        {"grade": 12.5},
    )

    clusters = registry.clustering.get_clusters()

    assert assignment in clusters
