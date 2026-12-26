from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ml_model import MLModel
from app.models.prediction import Prediction

type PredictionWithModel = tuple[Prediction, MLModel]


class PredictionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        student_id: UUID,
        model_id: UUID,
        input_features: dict[str, JsonValue],
        result: dict[str, JsonValue],
        explanation: dict[str, JsonValue] | None = None,
    ) -> Prediction:
        prediction = Prediction(
            student_id=student_id,
            model_id=model_id,
            input_features=input_features,
            result=result,
            explanation=explanation,
        )

        self.session.add(prediction)
        self.session.flush()
        self.session.refresh(prediction)

        return prediction

    def get_by_id(
        self,
        prediction_id: UUID,
    ) -> Prediction | None:
        return self.session.get(
            Prediction,
            prediction_id,
        )

    def get_with_model(
        self,
        prediction_id: UUID,
    ) -> PredictionWithModel | None:
        statement = (
            select(Prediction, MLModel)
            .join(
                MLModel,
                Prediction.model_id == MLModel.id,
            )
            .where(Prediction.id == prediction_id)
        )

        row = self.session.execute(
            statement,
        ).one_or_none()

        if row is None:
            return None

        return row[0], row[1]

    def list_by_student(
        self,
        student_id: UUID,
        offset: int = 0,
        limit: int = 20,
        model_type: str | None = None,
    ) -> list[PredictionWithModel]:
        statement = (
            select(Prediction, MLModel)
            .join(
                MLModel,
                Prediction.model_id == MLModel.id,
            )
            .where(Prediction.student_id == student_id)
        )

        if model_type is not None:
            statement = statement.where(
                MLModel.model_type == model_type,
            )

        statement = (
            statement.order_by(
                Prediction.created_at.desc(),
                Prediction.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )

        rows = self.session.execute(statement).all()

        return [(prediction, model) for prediction, model in rows]

    def count_by_student(
        self,
        student_id: UUID,
        model_type: str | None = None,
    ) -> int:
        statement = (
            select(func.count(Prediction.id))
            .select_from(Prediction)
            .join(
                MLModel,
                Prediction.model_id == MLModel.id,
            )
            .where(Prediction.student_id == student_id)
        )

        if model_type is not None:
            statement = statement.where(
                MLModel.model_type == model_type,
            )

        return self.session.scalar(statement) or 0

    def get_latest_by_student(
        self,
        student_id: UUID,
        model_type: str,
    ) -> PredictionWithModel | None:
        predictions = self.list_by_student(
            student_id=student_id,
            offset=0,
            limit=1,
            model_type=model_type,
        )

        return predictions[0] if predictions else None
