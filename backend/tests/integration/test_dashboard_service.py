from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.ml.contracts import ProviderMetadata
from app.models.student import Student
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository
from app.schemas.dashboard import DashboardSummaryResponse
from app.services.dashboard import DashboardService


@pytest.fixture
def service(db_session):
    return DashboardService(db_session)


def create_student(session, is_active=True):
    student = Student(
        student_code=f"TEST-{uuid4().hex}",
        is_active=is_active,
    )

    session.add(student)
    session.flush()

    return student


def create_prediction(
    session,
    student,
    model_type="academic",
    risk_level="medium",
    is_mock=True,
    created_at=None,
):
    model = MLModelRepository(session).get_or_register(
        ProviderMetadata(
            name=f"Test {model_type} {is_mock}",
            model_type=model_type,
            version="0.1.0",
            is_mock=is_mock,
        ),
    )

    results = {
        "academic": {
            "risk_level": risk_level,
            "predicted_pass_rate": 0.65,
        },
        "dropout": {
            "risk_level": risk_level,
            "dropout_probability": 0.85,
            "predicted_class": "dropout",
        },
        "clustering": {
            "cluster_id": 0,
            "label": "Test cluster",
            "characteristics": {},
        },
    }

    prediction = PredictionRepository(session).create(
        student_id=student.id,
        model_id=model.id,
        input_features={"grade": 12.5},
        result=results[model_type],
    )

    if created_at is not None:
        prediction.created_at = created_at
        session.flush()

    return prediction


def test_empty_dashboard(service):
    summary = service.get_summary()

    assert summary.students.total_students == 0
    assert summary.students.active_students == 0
    assert summary.students.inactive_students == 0
    assert summary.predictions.total_predictions == 0
    assert summary.academic_risk.unassessed == 0
    assert summary.dropout_risk.unassessed == 0
    assert summary.recent_predictions == []
    assert summary.includes_mock_predictions is False


def test_dashboard_student_statistics(
    service,
    db_session,
):
    create_student(db_session)
    create_student(db_session)
    create_student(db_session, is_active=False)

    summary = service.get_summary()

    assert summary.students.total_students == 3
    assert summary.students.active_students == 2
    assert summary.students.inactive_students == 1


def test_dashboard_prediction_statistics(
    service,
    db_session,
):
    student = create_student(db_session)

    create_prediction(db_session, student, "academic")
    create_prediction(db_session, student, "academic")
    create_prediction(db_session, student, "dropout")
    create_prediction(db_session, student, "clustering")

    summary = service.get_summary()

    assert summary.predictions.total_predictions == 4
    assert summary.predictions.academic_predictions == 2
    assert summary.predictions.dropout_predictions == 1
    assert summary.predictions.clustering_predictions == 1


def test_dashboard_risk_distributions(
    service,
    db_session,
):
    first = create_student(db_session)
    second = create_student(db_session)

    create_prediction(
        db_session,
        first,
        "academic",
        risk_level="low",
    )

    create_prediction(
        db_session,
        second,
        "academic",
        risk_level="high",
    )

    create_prediction(
        db_session,
        first,
        "dropout",
        risk_level="medium",
    )

    summary = service.get_summary()

    assert summary.academic_risk.model_dump() == {
        "low": 1,
        "medium": 0,
        "high": 1,
        "unassessed": 0,
    }

    assert summary.dropout_risk.model_dump() == {
        "low": 0,
        "medium": 1,
        "high": 0,
        "unassessed": 1,
    }


def test_dashboard_counts_latest_risk_only(
    service,
    db_session,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    create_prediction(
        db_session,
        student,
        risk_level="low",
        created_at=now - timedelta(days=1),
    )

    create_prediction(
        db_session,
        student,
        risk_level="high",
        created_at=now,
    )

    summary = service.get_summary()

    assert summary.predictions.total_predictions == 2
    assert summary.academic_risk.low == 0
    assert summary.academic_risk.high == 1


def test_dashboard_excludes_inactive_student_risk(
    service,
    db_session,
):
    student = create_student(
        db_session,
        is_active=False,
    )

    create_prediction(
        db_session,
        student,
        risk_level="high",
    )

    summary = service.get_summary()

    assert summary.students.inactive_students == 1
    assert summary.predictions.total_predictions == 1
    assert summary.academic_risk.high == 0
    assert len(summary.recent_predictions) == 1


def test_dashboard_recent_prediction_limit(
    service,
    db_session,
):
    student = create_student(db_session)

    for _ in range(12):
        create_prediction(db_session, student)

    summary = service.get_summary()

    assert summary.predictions.total_predictions == 12
    assert len(summary.recent_predictions) == 10


def test_dashboard_recent_prediction_order(
    service,
    db_session,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    first = create_prediction(
        db_session,
        student,
        created_at=now - timedelta(days=1),
    )

    second = create_prediction(
        db_session,
        student,
        created_at=now,
    )

    summary = service.get_summary()

    assert [item.id for item in summary.recent_predictions] == [second.id, first.id]


def test_dashboard_recent_prediction_mapping(
    service,
    db_session,
):
    student = create_student(db_session)

    prediction = create_prediction(
        db_session,
        student,
        "dropout",
    )

    summary = service.get_summary()

    recent = summary.recent_predictions[0]

    assert recent.id == prediction.id
    assert recent.student_id == student.id
    assert recent.model.id == prediction.model_id
    assert recent.model.model_type == "dropout"
    assert recent.model.is_mock is True
    assert recent.result == prediction.result
    assert recent.input_features == prediction.input_features
    assert recent.explanation_available is False


@pytest.mark.parametrize(
    "is_mock",
    [True, False],
)
def test_dashboard_mock_detection(
    service,
    db_session,
    is_mock,
):
    student = create_student(db_session)

    create_prediction(
        db_session,
        student,
        is_mock=is_mock,
    )

    summary = service.get_summary()

    assert summary.includes_mock_predictions is is_mock


def test_dashboard_detects_historical_mock_predictions(
    service,
    db_session,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    create_prediction(
        db_session,
        student,
        is_mock=True,
        created_at=now - timedelta(days=2),
    )

    for index in range(10):
        create_prediction(
            db_session,
            student,
            is_mock=False,
            created_at=now + timedelta(seconds=index),
        )

    summary = service.get_summary()

    assert summary.includes_mock_predictions is True

    assert all(not item.model.is_mock for item in summary.recent_predictions)


def test_dashboard_generated_at_is_utc(service):
    before = datetime.now(UTC)

    summary = service.get_summary()

    after = datetime.now(UTC)

    assert summary.generated_at.tzinfo is not None
    assert before <= summary.generated_at <= after


def test_dashboard_response_schema(
    service,
    db_session,
):
    student = create_student(db_session)

    create_prediction(db_session, student, "academic")
    create_prediction(db_session, student, "dropout")
    create_prediction(db_session, student, "clustering")

    summary = service.get_summary()

    restored = DashboardSummaryResponse.model_validate_json(
        summary.model_dump_json(),
    )

    assert restored == summary


def test_dashboard_does_not_create_predictions(
    service,
    db_session,
):
    student = create_student(db_session)

    repository = PredictionRepository(db_session)

    assert repository.count_by_student(student.id) == 0

    first = service.get_summary()
    second = service.get_summary()

    assert first.predictions.total_predictions == 0
    assert second.predictions.total_predictions == 0

    assert repository.count_by_student(student.id) == 0

    assert first.academic_risk.unassessed == 1
    assert second.dropout_risk.unassessed == 1


def test_dashboard_aggregation_invariants(
    service,
    db_session,
):
    first = create_student(db_session)
    second = create_student(db_session)

    create_student(db_session, is_active=False)

    create_prediction(db_session, first, "academic")
    create_prediction(db_session, first, "dropout")
    create_prediction(db_session, second, "clustering")

    summary = service.get_summary()

    assert summary.students.total_students == (
        summary.students.active_students + summary.students.inactive_students
    )

    assert summary.predictions.total_predictions == (
        summary.predictions.academic_predictions
        + summary.predictions.dropout_predictions
        + summary.predictions.clustering_predictions
    )

    for distribution in (
        summary.academic_risk,
        summary.dropout_risk,
    ):
        assert (
            distribution.low + distribution.medium + distribution.high + distribution.unassessed
        ) == summary.students.active_students
