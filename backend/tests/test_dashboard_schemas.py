from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.schemas.dashboard import (
    DashboardSummaryResponse,
    PredictionStatistics,
    RiskDistribution,
    StudentStatistics,
)


def test_student_statistics() -> None:
    statistics = StudentStatistics(
        total_students=200,
        active_students=185,
        inactive_students=15,
    )

    assert statistics.total_students == 200
    assert statistics.active_students == 185
    assert statistics.inactive_students == 15


def test_default_risk_distribution() -> None:
    distribution = RiskDistribution()

    assert distribution.low == 0
    assert distribution.medium == 0
    assert distribution.high == 0
    assert distribution.unassessed == 0


def test_risk_distribution() -> None:
    distribution = RiskDistribution(
        low=80,
        medium=48,
        high=32,
        unassessed=25,
    )

    assert distribution.high == 32
    assert distribution.unassessed == 25


@pytest.mark.parametrize(
    "field",
    ["low", "medium", "high", "unassessed"],
)
def test_invalid_risk_distribution(field: str) -> None:
    with pytest.raises(ValidationError):
        RiskDistribution(**{field: -1})


def test_prediction_statistics() -> None:
    statistics = PredictionStatistics(
        total_predictions=340,
        academic_predictions=170,
        dropout_predictions=150,
        clustering_predictions=20,
    )

    assert statistics.total_predictions == 340
    assert statistics.academic_predictions == 170


def test_invalid_student_statistics() -> None:
    with pytest.raises(ValidationError):
        StudentStatistics(
            total_students=-1,
            active_students=0,
            inactive_students=0,
        )


def test_invalid_prediction_statistics() -> None:
    with pytest.raises(ValidationError):
        PredictionStatistics(
            total_predictions=-1,
            academic_predictions=0,
            dropout_predictions=0,
            clustering_predictions=0,
        )


def test_dashboard_summary_response() -> None:
    response = DashboardSummaryResponse(
        students=StudentStatistics(
            total_students=200,
            active_students=185,
            inactive_students=15,
        ),
        predictions=PredictionStatistics(
            total_predictions=340,
            academic_predictions=170,
            dropout_predictions=150,
            clustering_predictions=20,
        ),
        academic_risk=RiskDistribution(
            low=90,
            medium=55,
            high=25,
            unassessed=15,
        ),
        dropout_risk=RiskDistribution(
            low=80,
            medium=48,
            high=32,
            unassessed=25,
        ),
        recent_predictions=[],
        includes_mock_predictions=True,
        generated_at=datetime.now(UTC),
    )

    assert response.students.total_students == 200
    assert response.dropout_risk.high == 32
    assert response.includes_mock_predictions is True


def test_empty_dashboard_summary() -> None:
    response = DashboardSummaryResponse(
        students=StudentStatistics(
            total_students=0,
            active_students=0,
            inactive_students=0,
        ),
        predictions=PredictionStatistics(
            total_predictions=0,
            academic_predictions=0,
            dropout_predictions=0,
            clustering_predictions=0,
        ),
        academic_risk=RiskDistribution(),
        dropout_risk=RiskDistribution(),
        recent_predictions=[],
        includes_mock_predictions=False,
        generated_at=datetime.now(UTC),
    )

    assert response.students.total_students == 0
    assert response.predictions.total_predictions == 0
    assert response.recent_predictions == []
    assert response.includes_mock_predictions is False
