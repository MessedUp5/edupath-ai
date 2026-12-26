from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import PredictionQueryServiceDependency, PredictionServiceDependency
from app.schemas.common import ErrorResponse
from app.schemas.prediction import (
    AcademicPredictionResponse,
    DropoutPredictionResponse,
    PredictionExplanationResponse,
    PredictionRequest,
    PredictionResponse,
)

router = APIRouter(
    prefix="/predictions",
    tags=["Predictions"],
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Invalid prediction request",
        },
        404: {
            "model": ErrorResponse,
            "description": "Student not found",
        },
        422: {
            "model": ErrorResponse,
            "description": "Request validation failed",
        },
        500: {
            "model": ErrorResponse,
            "description": "Internal server error",
        },
        503: {
            "model": ErrorResponse,
            "description": "ML provider or model unavailable",
        },
    },
)


@router.post(
    "/academic",
    response_model=AcademicPredictionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate an academic performance prediction",
)
def predict_academic(
    request: PredictionRequest,
    service: PredictionServiceDependency,
) -> AcademicPredictionResponse:
    return service.predict_academic(request)


@router.post(
    "/dropout",
    response_model=DropoutPredictionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a dropout risk prediction",
)
def predict_dropout(
    request: PredictionRequest,
    service: PredictionServiceDependency,
) -> DropoutPredictionResponse:
    return service.predict_dropout(request)


@router.get(
    "/{prediction_id}",
    response_model=PredictionResponse,
    summary="Retrieve a stored prediction",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Prediction not found",
        },
    },
)
def get_prediction(
    prediction_id: UUID,
    service: PredictionQueryServiceDependency,
) -> PredictionResponse:
    return service.get_prediction(prediction_id)


@router.get(
    "/{prediction_id}/explanation",
    response_model=PredictionExplanationResponse,
    summary="Retrieve a stored prediction explanation",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Prediction or explanation not found",
        },
    },
)
def get_prediction_explanation(
    prediction_id: UUID,
    service: PredictionQueryServiceDependency,
) -> PredictionExplanationResponse:
    return service.get_explanation(prediction_id)
