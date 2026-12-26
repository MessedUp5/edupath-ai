from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.repositories.prediction import PredictionRepository
from app.repositories.student import StudentRepository
from app.schemas.common import PaginationMeta, PaginationParams
from app.schemas.prediction import (
    PredictionExplanation,
    PredictionExplanationResponse,
    PredictionListResponse,
    PredictionResponse,
    PredictionType,
)
from app.services.prediction_mapper import (
    build_prediction_response,
)


class PredictionQueryService:
    def __init__(
        self,
        session: Session,
    ) -> None:
        self.students = StudentRepository(session)
        self.predictions = PredictionRepository(session)

    def get_prediction(
        self,
        prediction_id: UUID,
    ) -> PredictionResponse:
        record = self.predictions.get_with_model(
            prediction_id,
        )

        if record is None:
            raise NotFoundError(
                code="PREDICTION_NOT_FOUND",
                message="The requested prediction was not found.",
            )

        prediction, model = record

        return build_prediction_response(
            prediction,
            model,
        )

    def list_student_predictions(
        self,
        student_id: UUID,
        pagination: PaginationParams,
        model_type: PredictionType | None = None,
    ) -> PredictionListResponse:
        student = self.students.get_by_id(student_id)

        if student is None:
            raise NotFoundError(
                code="STUDENT_NOT_FOUND",
                message="The requested student was not found.",
            )

        records = self.predictions.list_by_student(
            student_id=student_id,
            offset=pagination.offset,
            limit=pagination.page_size,
            model_type=model_type,
        )

        total = self.predictions.count_by_student(
            student_id=student_id,
            model_type=model_type,
        )

        return PredictionListResponse(
            items=[build_prediction_response(prediction, model) for prediction, model in records],
            pagination=PaginationMeta.from_total(
                pagination,
                total,
            ),
        )

    def get_explanation(
        self,
        prediction_id: UUID,
    ) -> PredictionExplanationResponse:
        record = self.predictions.get_with_model(
            prediction_id,
        )

        if record is None:
            raise NotFoundError(
                code="PREDICTION_NOT_FOUND",
                message="The requested prediction was not found.",
            )

        prediction, model = record

        if prediction.explanation is None:
            raise NotFoundError(
                code="EXPLANATION_NOT_FOUND",
                message="No explanation is available for this prediction.",
            )

        explanation = PredictionExplanation.model_validate(
            prediction.explanation,
        )

        return PredictionExplanationResponse(
            prediction_id=prediction.id,
            is_mock=model.is_mock,
            explanation=explanation,
        )
