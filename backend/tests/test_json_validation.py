from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.json_validation import validate_finite_json
from app.schemas.prediction import PredictionRequest


@pytest.mark.parametrize(
    "value",
    [
        0,
        12.5,
        -5.2,
        None,
        True,
        "example",
        {"grade": 12.5},
        [1, 2.5, None],
        {"nested": [{"grade": 15.0}]},
    ],
)
def test_valid_json_values(value):
    validate_finite_json(value)


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        {"grade": float("nan")},
        [float("inf")],
        {"nested": [{"grade": float("-inf")}]},
    ],
)
def test_non_finite_json_values(value):
    with pytest.raises(
        ValueError,
        match="JSON numbers must be finite",
    ):
        validate_finite_json(value)


@pytest.mark.parametrize(
    "features",
    [
        {"grade": float("nan")},
        {"grade": float("inf")},
        {"grade": float("-inf")},
        {"nested": {"grade": float("nan")}},
        {"grades": [10, float("inf")]},
        {"nested": [{"grade": float("-inf")}]},
    ],
)
def test_prediction_request_rejects_non_finite_features(
    features,
):
    with pytest.raises(
        ValidationError,
        match="JSON numbers must be finite",
    ):
        PredictionRequest(
            student_id=uuid4(),
            features=features,
        )


def test_prediction_request_preserves_valid_features():
    features = {
        "grade": 12.5,
        "approved": 4,
        "scholarship": True,
        "optional": None,
        "nested": {
            "grades": [10.0, 12.5, 15.0],
        },
    }

    request = PredictionRequest(
        student_id=uuid4(),
        features=features,
    )

    assert request.features == features
