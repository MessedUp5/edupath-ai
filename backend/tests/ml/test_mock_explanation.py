from copy import deepcopy

import pytest

from app.ml.providers.mock_academic import MockAcademicProvider
from app.ml.providers.mock_dropout import MockDropoutProvider
from app.ml.providers.mock_explanation import build_mock_explanation


def test_explanation_metadata() -> None:
    explanation = build_mock_explanation(
        features={"grade": 12.5},
        prediction=0.65,
        output_label="predicted_pass_rate",
    )

    assert explanation.method == "mock"
    assert explanation.output_space == "probability"
    assert explanation.output_label == "predicted_pass_rate"
    assert explanation.base_value == 0.5


def test_explanation_preserves_feature_names() -> None:
    features = {"grade": 12.5, "approved": 4}

    explanation = build_mock_explanation(
        features,
        0.65,
        "predicted_pass_rate",
    )

    assert {item.feature for item in explanation.features} == set(features)


def test_explanation_preserves_feature_values() -> None:
    features = {
        "grade": 12.5,
        "approved": 4,
        "programme": "Computer Science",
        "additional": {"values": [1, 2]},
        "missing": None,
    }

    explanation = build_mock_explanation(
        features,
        0.65,
        "predicted_pass_rate",
    )

    assert {item.feature: item.value for item in explanation.features} == features


@pytest.mark.parametrize(
    "prediction",
    [0.0, 0.15, 0.5, 0.82, 1.0],
)
def test_explanation_reconstructs_prediction(
    prediction: float,
) -> None:
    explanation = build_mock_explanation(
        {"grade": 12.5, "approved": 4, "enrolled": 6},
        prediction,
        "dropout_probability",
    )

    reconstructed = explanation.base_value + sum(item.contribution for item in explanation.features)

    assert reconstructed == pytest.approx(
        prediction,
        abs=1e-6,
    )


def test_explanation_is_deterministic() -> None:
    features = {"grade": 12.5, "approved": 4}

    first = build_mock_explanation(
        features,
        0.65,
        "predicted_pass_rate",
    )

    second = build_mock_explanation(
        features,
        0.65,
        "predicted_pass_rate",
    )

    assert first == second


def test_explanation_independent_of_key_order() -> None:
    first = build_mock_explanation(
        {"grade": 12.5, "approved": 4},
        0.65,
        "predicted_pass_rate",
    )

    second = build_mock_explanation(
        {"approved": 4, "grade": 12.5},
        0.65,
        "predicted_pass_rate",
    )

    assert first == second


def test_explanation_does_not_mutate_features() -> None:
    features = {
        "grade": 12.5,
        "nested": {"values": [1, 2]},
    }

    original = deepcopy(features)

    build_mock_explanation(
        features,
        0.65,
        "predicted_pass_rate",
    )

    assert features == original


def test_explanation_sorted_by_absolute_contribution() -> None:
    explanation = build_mock_explanation(
        {"a": 1, "b": 2, "c": 3, "d": 4},
        0.82,
        "dropout_probability",
    )

    magnitudes = [abs(item.contribution) for item in explanation.features]

    assert magnitudes == sorted(
        magnitudes,
        reverse=True,
    )


def test_single_feature_explanation() -> None:
    explanation = build_mock_explanation(
        {"grade": 12.5},
        0.82,
        "dropout_probability",
    )

    assert len(explanation.features) == 1

    assert explanation.features[0].contribution == (pytest.approx(0.32))


def test_empty_feature_explanation() -> None:
    explanation = build_mock_explanation(
        {},
        0.65,
        "predicted_pass_rate",
    )

    assert explanation.features == []
    assert explanation.base_value == 0.65


def test_academic_provider_explanation() -> None:
    inference = MockAcademicProvider().predict(
        {"grade": 12.5, "approved": 4},
    )

    explanation = inference.explanation

    assert explanation is not None
    assert explanation.method == "mock"
    assert explanation.output_label == "predicted_pass_rate"

    reconstructed = explanation.base_value + sum(item.contribution for item in explanation.features)

    assert reconstructed == pytest.approx(
        inference.result.predicted_pass_rate,
        abs=1e-6,
    )


def test_dropout_provider_explanation() -> None:
    inference = MockDropoutProvider().predict(
        {"grade": 12.5, "approved": 4},
    )

    explanation = inference.explanation

    assert explanation is not None
    assert explanation.method == "mock"
    assert explanation.output_label == "dropout_probability"

    reconstructed = explanation.base_value + sum(item.contribution for item in explanation.features)

    assert reconstructed == pytest.approx(
        inference.result.dropout_probability,
        abs=1e-6,
    )
