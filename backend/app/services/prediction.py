from copy import deepcopy
from uuid import UUID

from pydantic import JsonValue
from sqlalchemy.orm import Session

from app.core.exceptions import (
    BadRequestError,
    NotFoundError,
    ServiceUnavailableError,
)
from app.ml.contracts import ClusterAssignment, ProviderMetadata
from app.ml.registry import ProviderRegistry
from app.models.ml_model import MLModel
from app.models.prediction import Prediction
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository
from app.repositories.student import StudentRepository
from app.schemas.prediction import (
    AcademicPredictionResponse,
    AcademicPredictionResult,
    DropoutPredictionResponse,
    DropoutPredictionResult,
    PredictionExplanation,
    PredictionRequest,
    PredictionResponse,
)
from app.services.prediction_mapper import build_prediction_response


class PredictionService:
    def __init__(
        self,
        session: Session,
        providers: ProviderRegistry,
    ) -> None:
        self.session = session
        self.providers = providers

        self.students = StudentRepository(session)
        self.models = MLModelRepository(session)
        self.predictions = PredictionRepository(session)

    def _ensure_student_eligible(
        self,
        student_id: UUID,
    ) -> None:
        student = self.students.get_by_id(student_id)

        if student is None:
            raise NotFoundError(
                code="STUDENT_NOT_FOUND",
                message="The requested student was not found.",
            )

        if not student.is_active:
            raise BadRequestError(
                code="STUDENT_INACTIVE",
                message="Predictions require an active student.",
            )

    def _get_active_model(
        self,
        metadata: ProviderMetadata,
    ) -> MLModel:
        model = self.models.get_or_register(metadata)

        if not model.is_active:
            raise ServiceUnavailableError(
                code="ML_MODEL_INACTIVE",
                message="The requested ML model is inactive.",
            )

        return model

    def _persist_prediction(
        self,
        student_id: UUID,
        model: MLModel,
        features: dict[str, JsonValue],
        result: dict[str, JsonValue],
        explanation: PredictionExplanation | None,
    ) -> Prediction:
        return self.predictions.create(
            student_id=student_id,
            model_id=model.id,
            input_features=features,
            result=result,
            explanation=(explanation.model_dump(mode="json") if explanation is not None else None),
        )

    def predict_academic(
        self,
        request: PredictionRequest,
    ) -> AcademicPredictionResponse:
        try:
            self._ensure_student_eligible(
                request.student_id,
            )

            provider = self.providers.academic

            model = self._get_active_model(
                provider.metadata,
            )

            features = deepcopy(request.features)

            inference = provider.predict(
                deepcopy(features),
            )

            result = AcademicPredictionResult.model_validate(
                inference.result.model_dump(mode="json"),
            )

            prediction = self._persist_prediction(
                student_id=request.student_id,
                model=model,
                features=features,
                result=result.model_dump(mode="json"),
                explanation=inference.explanation,
            )

            response = AcademicPredictionResponse.model_validate(
                build_prediction_response(
                    prediction,
                    model,
                ).model_dump(mode="json"),
            )

            self.session.commit()

            return response

        except Exception:
            self.session.rollback()
            raise

    def predict_dropout(
        self,
        request: PredictionRequest,
    ) -> DropoutPredictionResponse:
        try:
            self._ensure_student_eligible(
                request.student_id,
            )

            provider = self.providers.dropout

            model = self._get_active_model(
                provider.metadata,
            )

            features = deepcopy(request.features)

            inference = provider.predict(
                deepcopy(features),
            )

            result = DropoutPredictionResult.model_validate(
                inference.result.model_dump(mode="json"),
            )

            prediction = self._persist_prediction(
                student_id=request.student_id,
                model=model,
                features=features,
                result=result.model_dump(mode="json"),
                explanation=inference.explanation,
            )

            response = DropoutPredictionResponse.model_validate(
                build_prediction_response(
                    prediction,
                    model,
                ).model_dump(mode="json"),
            )

            self.session.commit()

            return response

        except Exception:
            self.session.rollback()
            raise

    def predict_clustering(
        self,
        request: PredictionRequest,
    ) -> PredictionResponse:
        try:
            self._ensure_student_eligible(
                request.student_id,
            )

            provider = self.providers.clustering

            model = self._get_active_model(
                provider.metadata,
            )

            features = deepcopy(request.features)

            inference = provider.predict(
                deepcopy(features),
            )

            assignment = ClusterAssignment.model_validate(
                inference.model_dump(mode="json"),
            )

            prediction = self._persist_prediction(
                student_id=request.student_id,
                model=model,
                features=features,
                result=assignment.model_dump(mode="json"),
                explanation=None,
            )

            response = build_prediction_response(
                prediction,
                model,
            )

            self.session.commit()

            return response

        except Exception:
            self.session.rollback()
            raise
