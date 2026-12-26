from app.models.ml_model import MLModel
from app.models.prediction import Prediction
from app.schemas.prediction import (
    PredictionModelInfo,
    PredictionResponse,
)


def build_model_info(
    model: MLModel,
) -> PredictionModelInfo:
    return PredictionModelInfo(
        id=model.id,
        name=model.name,
        model_type=model.model_type,
        version=model.version,
        is_mock=model.is_mock,
    )


def build_prediction_response(
    prediction: Prediction,
    model: MLModel,
) -> PredictionResponse:
    return PredictionResponse(
        id=prediction.id,
        student_id=prediction.student_id,
        model=build_model_info(model),
        input_features=prediction.input_features,
        result=prediction.result,
        explanation_available=(prediction.explanation is not None),
        created_at=prediction.created_at,
    )
