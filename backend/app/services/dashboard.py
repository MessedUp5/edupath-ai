from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.repositories.dashboard import DashboardRepository
from app.schemas.dashboard import DashboardSummaryResponse
from app.services.prediction_mapper import build_prediction_response


class DashboardService:
    RECENT_PREDICTIONS_LIMIT = 10

    def __init__(self, session: Session) -> None:
        self.repository = DashboardRepository(session)

    def get_summary(self) -> DashboardSummaryResponse:
        students = self.repository.get_student_statistics()

        predictions = self.repository.get_prediction_statistics()

        academic_risk = self.repository.get_risk_distribution(
            "academic",
        )

        dropout_risk = self.repository.get_risk_distribution(
            "dropout",
        )

        recent_records = self.repository.list_recent_predictions(
            limit=self.RECENT_PREDICTIONS_LIMIT,
        )

        recent_predictions = [
            build_prediction_response(prediction, model) for prediction, model in recent_records
        ]

        return DashboardSummaryResponse(
            students=students,
            predictions=predictions,
            academic_risk=academic_risk,
            dropout_risk=dropout_risk,
            recent_predictions=recent_predictions,
            includes_mock_predictions=(self.repository.includes_mock_predictions()),
            generated_at=datetime.now(UTC),
        )
