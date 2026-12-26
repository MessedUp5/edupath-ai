from copy import deepcopy

import pytest

from app.ml.interfaces import DropoutPredictionProvider
from app.ml.providers.mock_dropout import MockDropoutProvider
from app.ml.providers.mock_utils import dropout_risk_level


def test_provider_interface() -> None:
    assert isinstance(
        MockDropoutProvider(),
        DropoutPredictionProvider,
    )


def test_provider_metadata() -> None:
    metadata = MockDropoutProvider().metadata

    assert metadata.name == "Dropout Risk Mock"
    assert metadata.model_type == "dropout"
    assert metadata.version == "0.1.0"
    assert metadata.is_mock is True


def test_dropout_prediction() -> None:
    provider = MockDropoutProvider()

    inference = provider.predict(
        {"grade": 12.5, "approved": 4},
    )

    assert 0.05 <= inference.result.dropout_probability <= 0.95

    assert inference.result.risk_level in {
        "low",
        "medium",
        "high",
    }

    assert inference.result.predicted_class in {
        "dropout",
        "enrolled",
        "graduate",
    }


def test_prediction_is_deterministic() -> None:
    provider = MockDropoutProvider()
    features = {"grade": 12.5}

    assert provider.predict(features) == provider.predict(features)


def test_prediction_independent_of_key_order() -> None:
    provider = MockDropoutProvider()

    first = provider.predict(
        {"grade": 12.5, "approved": 4},
    )

    second = provider.predict(
        {"approved": 4, "grade": 12.5},
    )

    assert first == second


def test_prediction_consistent_across_instances() -> None:
    features = {"grade": 12.5}

    assert MockDropoutProvider().predict(features) == MockDropoutProvider().predict(features)


def test_prediction_does_not_mutate_features() -> None:
    provider = MockDropoutProvider()

    features = {
        "grade": 12.5,
        "nested": {"values": [1, 2, 3]},
    }

    original = deepcopy(features)

    provider.predict(features)

    assert features == original


def test_prediction_without_finalized_features() -> None:
    inference = MockDropoutProvider().predict(
        {"temporary_feature": "example"},
    )

    assert 0 <= inference.result.dropout_probability <= 1


def test_class_probabilities_sum_to_one() -> None:
    provider = MockDropoutProvider()

    for value in range(100):
        probabilities = provider.predict_probabilities(
            {"value": value},
        )

        assert sum(probabilities.values()) == pytest.approx(1.0)


def test_class_probabilities_are_valid() -> None:
    provider = MockDropoutProvider()

    for value in range(100):
        probabilities = provider.predict_probabilities(
            {"value": value},
        )

        assert set(probabilities) == {
            "dropout",
            "enrolled",
            "graduate",
        }

        assert all(0 <= probability <= 1 for probability in probabilities.values())


def test_predicted_class_matches_highest_probability() -> None:
    provider = MockDropoutProvider()

    for value in range(100):
        features = {"value": value}

        probabilities = provider.predict_probabilities(features)
        inference = provider.predict(features)

        assert inference.result.predicted_class == max(
            probabilities,
            key=probabilities.__getitem__,
        )


def test_dropout_probability_matches_distribution() -> None:
    provider = MockDropoutProvider()

    features = {"grade": 12.5}

    probabilities = provider.predict_probabilities(features)
    inference = provider.predict(features)

    assert inference.result.dropout_probability == probabilities["dropout"]


def test_prediction_risk_consistency() -> None:
    provider = MockDropoutProvider()

    for value in range(100):
        inference = provider.predict({"value": value})

        expected = dropout_risk_level(
            inference.result.dropout_probability,
        )

        assert inference.result.risk_level == expected


def test_explanation_available() -> None:
    inference = MockDropoutProvider().predict(
        {"grade": 12.5},
    )

    assert inference.explanation is not None
    assert inference.explanation.method == "mock"


def test_all_outcome_classes_are_represented() -> None:
    provider = MockDropoutProvider()

    classes = {provider.predict({"value": value}).result.predicted_class for value in range(200)}

    assert classes == {
        "dropout",
        "enrolled",
        "graduate",
    }


@pytest.mark.parametrize(
    ("probability", "expected"),
    [
        (0.0, "low"),
        (0.2999, "low"),
        (0.30, "medium"),
        (0.6999, "medium"),
        (0.70, "high"),
        (1.0, "high"),
    ],
)
def test_dropout_risk_boundaries(
    probability: float,
    expected: str,
) -> None:
    assert dropout_risk_level(probability) == expected
