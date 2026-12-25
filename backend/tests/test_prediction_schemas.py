from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.common import PaginationMeta, PaginationParams
from app.schemas.prediction import (
    AcademicPredictionResponse,
    AcademicPredictionResult,
    DropoutPredictionResponse,
    DropoutPredictionResult,
    FeatureContribution,
    PredictionExplanation,
    PredictionExplanationResponse,
    PredictionListResponse,
    PredictionModelInfo,
    PredictionRequest,
)


def test_prediction_request() -> None:
    request = PredictionRequest(
        student_id=uuid4(),
        features={"curricular_units_approved": 4},
    )

    assert request.features["curricular_units_approved"] == 4


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"student_id": "invalid", "features": {"grade": 10}},
        {"student_id": uuid4()},
        {"student_id": uuid4(), "features": {}},
        {"student_id": uuid4(), "features": None},
        {"student_id": uuid4(), "features": []},
        {
            "student_id": uuid4(),
            "features": {"grade": 10},
            "unknown_field": True,
        },
    ],
)
def test_invalid_prediction_request(values: dict) -> None:
    with pytest.raises(ValidationError):
        PredictionRequest(**values)


def test_academic_prediction_result() -> None:
    result = AcademicPredictionResult(
        risk_level="medium",
        predicted_pass_rate=0.65,
    )

    assert result.risk_level == "medium"
    assert result.predicted_pass_rate == 0.65


@pytest.mark.parametrize("probability", [-0.1, 1.1])
def test_invalid_academic_probability(probability: float) -> None:
    with pytest.raises(ValidationError):
        AcademicPredictionResult(
            risk_level="medium",
            predicted_pass_rate=probability,
        )


def test_dropout_prediction_result() -> None:
    result = DropoutPredictionResult(
        risk_level="high",
        dropout_probability=0.82,
        predicted_class="dropout",
    )

    assert result.risk_level == "high"
    assert result.dropout_probability == 0.82
    assert result.predicted_class == "dropout"


@pytest.mark.parametrize(
    "values",
    [
        {
            "risk_level": "unknown",
            "dropout_probability": 0.5,
            "predicted_class": "dropout",
        },
        {
            "risk_level": "high",
            "dropout_probability": -0.1,
            "predicted_class": "dropout",
        },
        {
            "risk_level": "high",
            "dropout_probability": 1.1,
            "predicted_class": "dropout",
        },
        {
            "risk_level": "high",
            "dropout_probability": 0.8,
            "predicted_class": "unknown",
        },
    ],
)
def test_invalid_dropout_result(values: dict) -> None:
    with pytest.raises(ValidationError):
        DropoutPredictionResult(**values)


def test_feature_contribution() -> None:
    feature = FeatureContribution(
        feature="curricular_units_approved",
        value=4,
        contribution=-0.15,
    )

    assert feature.value == 4
    assert feature.contribution == -0.15


def test_prediction_explanation() -> None:
    explanation = PredictionExplanation(
        method="mock",
        output_label="dropout",
        output_space="probability",
        base_value=0.5,
        features=[
            FeatureContribution(
                feature="curricular_units_approved",
                value=4,
                contribution=0.32,
            )
        ],
    )

    assert explanation.method == "mock"
    assert explanation.output_label == "dropout"
    assert len(explanation.features) == 1


def test_prediction_model_info() -> None:
    model = PredictionModelInfo(
        id=uuid4(),
        name="Dropout Risk Mock",
        model_type="dropout",
        version="0.1.0",
        is_mock=True,
    )

    assert model.is_mock is True
    assert model.model_type == "dropout"


def test_academic_prediction_response() -> None:
    response = AcademicPredictionResponse(
        id=uuid4(),
        student_id=uuid4(),
        model=PredictionModelInfo(
            id=uuid4(),
            name="Academic Performance Mock",
            model_type="academic",
            version="0.1.0",
            is_mock=True,
        ),
        input_features={"grade": 13.5},
        result=AcademicPredictionResult(
            risk_level="medium",
            predicted_pass_rate=0.65,
        ),
        explanation_available=False,
        created_at=datetime.now(UTC),
    )

    assert response.model.is_mock is True
    assert response.result.predicted_pass_rate == 0.65


def test_dropout_prediction_response() -> None:
    response = DropoutPredictionResponse(
        id=uuid4(),
        student_id=uuid4(),
        model=PredictionModelInfo(
            id=uuid4(),
            name="Dropout Risk Mock",
            model_type="dropout",
            version="0.1.0",
            is_mock=True,
        ),
        input_features={"grade": 8},
        result=DropoutPredictionResult(
            risk_level="high",
            dropout_probability=0.82,
            predicted_class="dropout",
        ),
        explanation_available=True,
        created_at=datetime.now(UTC),
    )

    assert response.result.dropout_probability == 0.82
    assert response.explanation_available is True


def test_explanation_response() -> None:
    response = PredictionExplanationResponse(
        prediction_id=uuid4(),
        is_mock=True,
        explanation=PredictionExplanation(
            method="mock",
            output_label="dropout",
            output_space="probability",
            base_value=0.5,
            features=[],
        ),
    )

    assert response.is_mock is True
    assert response.explanation.method == "mock"


def test_prediction_list_response() -> None:
    response = PredictionListResponse(
        items=[],
        pagination=PaginationMeta.from_total(
            PaginationParams(),
            0,
        ),
    )

    assert response.items == []
    assert response.pagination.total_items == 0
