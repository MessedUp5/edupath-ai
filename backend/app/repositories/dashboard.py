from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ml_model import MLModel
from app.models.prediction import Prediction
from app.models.student import Student
from app.repositories.prediction import PredictionWithModel
from app.schemas.dashboard import (
    PredictionStatistics,
    RiskDistribution,
    StudentStatistics,
)


class DashboardRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_student_statistics(self) -> StudentStatistics:
        statement = select(
            func.count(Student.id),
            func.count(Student.id).filter(
                Student.is_active.is_(True),
            ),
            func.count(Student.id).filter(
                Student.is_active.is_(False),
            ),
        )

        total, active, inactive = self.session.execute(
            statement,
        ).one()

        return StudentStatistics(
            total_students=total,
            active_students=active,
            inactive_students=inactive,
        )

    def get_prediction_statistics(
        self,
    ) -> PredictionStatistics:
        statement = (
            select(
                MLModel.model_type,
                func.count(Prediction.id),
            )
            .join(
                Prediction,
                Prediction.model_id == MLModel.id,
            )
            .group_by(MLModel.model_type)
        )

        counts = dict(
            self.session.execute(statement).all(),
        )

        return PredictionStatistics(
            total_predictions=sum(counts.values()),
            academic_predictions=counts.get("academic", 0),
            dropout_predictions=counts.get("dropout", 0),
            clustering_predictions=counts.get("clustering", 0),
        )

    def list_recent_predictions(
        self,
        limit: int = 10,
    ) -> list[PredictionWithModel]:
        statement = (
            select(Prediction, MLModel)
            .join(
                MLModel,
                Prediction.model_id == MLModel.id,
            )
            .order_by(
                Prediction.created_at.desc(),
                Prediction.id.desc(),
            )
            .limit(limit)
        )

        return [(row[0], row[1]) for row in self.session.execute(statement).all()]

    def includes_mock_predictions(self) -> bool:
        statement = (
            select(Prediction.id)
            .join(
                MLModel,
                Prediction.model_id == MLModel.id,
            )
            .where(MLModel.is_mock.is_(True))
            .limit(1)
        )

        return (
            self.session.execute(
                statement,
            ).scalar_one_or_none()
            is not None
        )

    def get_risk_distribution(
        self,
        model_type: Literal["academic", "dropout"],
    ) -> RiskDistribution:
        ranked_predictions = (
            select(
                Prediction.student_id.label("student_id"),
                Prediction.result["risk_level"].astext.label("risk_level"),
                func.row_number()
                .over(
                    partition_by=Prediction.student_id,
                    order_by=(
                        Prediction.created_at.desc(),
                        Prediction.id.desc(),
                    ),
                )
                .label("row_number"),
            )
            .join(
                MLModel,
                Prediction.model_id == MLModel.id,
            )
            .join(
                Student,
                Prediction.student_id == Student.id,
            )
            .where(
                MLModel.model_type == model_type,
                Student.is_active.is_(True),
            )
            .subquery()
        )

        statement = (
            select(
                func.count(Student.id)
                .filter(
                    ranked_predictions.c.risk_level == "low",
                )
                .label("low"),
                func.count(Student.id)
                .filter(
                    ranked_predictions.c.risk_level == "medium",
                )
                .label("medium"),
                func.count(Student.id)
                .filter(
                    ranked_predictions.c.risk_level == "high",
                )
                .label("high"),
                func.count(Student.id).label("total"),
            )
            .select_from(Student)
            .outerjoin(
                ranked_predictions,
                (Student.id == ranked_predictions.c.student_id)
                & (ranked_predictions.c.row_number == 1),
            )
            .where(Student.is_active.is_(True))
        )

        low, medium, high, total = self.session.execute(
            statement,
        ).one()

        return RiskDistribution(
            low=low,
            medium=medium,
            high=high,
            unassessed=total - low - medium - high,
        )
