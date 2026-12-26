from copy import deepcopy

import pytest

from app.ml.interfaces import AcademicPredictionProvider
from app.ml.providers.mock_academic import MockAcademicProvider
from app.ml.providers.mock_utils import (
    academic_risk_level,
    deterministic_score,
)


def test_provider_interface() -> None:
    provider = MockAcademicProvider()

    assert isinstance(
        provider,
        AcademicPredictionProvider,
    )


def test_provider_metadata() -> None:
    metadata = MockAcademicProvider().metadata

    assert metadata.name == "Academic Performance Mock"
    assert metadata.model_type == "academic"
    assert metadata.version == "0.1.0"
    assert metadata.is_mock is True


def test_academic_prediction() -> None:
    provider = MockAcademicProvider()

    inference = provider.predict(
        {
            "curricular_units_enrolled": 6,
            "curricular_units_approved": 4,
        },
    )

    assert 0.10 <= inference.result.predicted_pass_rate <= 0.95
    assert inference.result.risk_level in {
        "low",
        "medium",
        "high",
    }


def test_prediction_is_deterministic() -> None:
    provider = MockAcademicProvider()
    features = {"grade": 12.5, "approved": 4}

    first = provider.predict(features)
    second = provider.predict(features)

    assert first == second


def test_prediction_independent_of_key_order() -> None:
    provider = MockAcademicProvider()

    first = provider.predict(
        {"grade": 12.5, "approved": 4},
    )

    second = provider.predict(
        {"approved": 4, "grade": 12.5},
    )

    assert first == second


def test_prediction_consistent_across_instances() -> None:
    features = {"grade": 12.5}

    first = MockAcademicProvider().predict(features)
    second = MockAcademicProvider().predict(features)

    assert first == second


def test_prediction_does_not_mutate_features() -> None:
    provider = MockAcademicProvider()

    features = {
        "grade": 12.5,
        "nested": {"values": [1, 2, 3]},
    }

    original = deepcopy(features)

    provider.predict(features)

    assert features == original


def test_prediction_without_finalized_features() -> None:
    provider = MockAcademicProvider()

    inference = provider.predict(
        {"temporary_feature": "example"},
    )

    assert 0 <= inference.result.predicted_pass_rate <= 1


def test_prediction_risk_consistency() -> None:
    provider = MockAcademicProvider()

    for value in range(100):
        inference = provider.predict({"value": value})

        expected = academic_risk_level(
            inference.result.predicted_pass_rate,
        )

        assert inference.result.risk_level == expected


def test_prediction_explanation_available() -> None:
    inference = MockAcademicProvider().predict(
        {"grade": 12.5},
    )

    assert inference.explanation is not None
    assert inference.explanation.method == "mock"


@pytest.mark.parametrize(
    ("pass_rate", "expected"),
    [
        (0.0, "high"),
        (0.3999, "high"),
        (0.40, "medium"),
        (0.6999, "medium"),
        (0.70, "low"),
        (1.0, "low"),
    ],
)
def test_academic_risk_boundaries(
    pass_rate: float,
    expected: str,
) -> None:
    assert academic_risk_level(pass_rate) == expected


def test_deterministic_score_range() -> None:
    for value in range(100):
        score = deterministic_score(
            {"value": value},
            namespace="test",
        )

        assert 0 <= score <= 1


def test_deterministic_score_namespaces() -> None:
    features = {"grade": 12.5}

    first = deterministic_score(
        features,
        namespace="academic",
    )

    second = deterministic_score(
        features,
        namespace="dropout",
    )

    assert first != second
