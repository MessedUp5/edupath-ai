from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.ml.contracts import ProviderMetadata
from app.models.student import Student
from app.repositories.dashboard import DashboardRepository
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository


@pytest.fixture
def repository(db_session):
    return DashboardRepository(db_session)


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
    is_mock=True,
):
    models = MLModelRepository(session)
    predictions = PredictionRepository(session)

    model = models.get_or_register(
        ProviderMetadata(
            name=f"Test {model_type} {is_mock}",
            model_type=model_type,
            version="0.1.0",
            is_mock=is_mock,
        ),
    )

    results = {
        "academic": {
            "risk_level": "medium",
            "predicted_pass_rate": 0.65,
        },
        "dropout": {
            "risk_level": "high",
            "dropout_probability": 0.85,
            "predicted_class": "dropout",
        },
        "clustering": {
            "cluster_id": 0,
            "label": "Test cluster",
        },
    }

    return predictions.create(
        student_id=student.id,
        model_id=model.id,
        input_features={"grade": 12.5},
        result=results[model_type],
    )


def test_empty_student_statistics(repository):
    statistics = repository.get_student_statistics()

    assert statistics.total_students == 0
    assert statistics.active_students == 0
    assert statistics.inactive_students == 0


def test_student_statistics(repository, db_session):
    create_student(db_session)
    create_student(db_session)
    create_student(db_session, is_active=False)

    statistics = repository.get_student_statistics()

    assert statistics.total_students == 3
    assert statistics.active_students == 2
    assert statistics.inactive_students == 1


def test_empty_prediction_statistics(repository):
    statistics = repository.get_prediction_statistics()

    assert statistics.total_predictions == 0
    assert statistics.academic_predictions == 0
    assert statistics.dropout_predictions == 0
    assert statistics.clustering_predictions == 0


def test_prediction_statistics(repository, db_session):
    student = create_student(db_session)

    create_prediction(db_session, student, "academic")
    create_prediction(db_session, student, "academic")
    create_prediction(db_session, student, "dropout")
    create_prediction(db_session, student, "clustering")

    statistics = repository.get_prediction_statistics()

    assert statistics.total_predictions == 4
    assert statistics.academic_predictions == 2
    assert statistics.dropout_predictions == 1
    assert statistics.clustering_predictions == 1


def test_statistics_include_inactive_students_history(
    repository,
    db_session,
):
    student = create_student(
        db_session,
        is_active=False,
    )

    create_prediction(db_session, student)

    statistics = repository.get_prediction_statistics()

    assert statistics.total_predictions == 1
    assert statistics.academic_predictions == 1


def test_empty_recent_predictions(repository):
    assert repository.list_recent_predictions() == []


def test_recent_predictions_order(repository, db_session):
    student = create_student(db_session)

    first = create_prediction(db_session, student)
    second = create_prediction(db_session, student)

    now = datetime.now(UTC)

    first.created_at = now - timedelta(days=1)
    second.created_at = now

    db_session.flush()

    records = repository.list_recent_predictions()

    assert [prediction.id for prediction, model in records] == [second.id, first.id]


def test_recent_predictions_limit(repository, db_session):
    student = create_student(db_session)

    for _ in range(5):
        create_prediction(db_session, student)

    records = repository.list_recent_predictions(limit=2)

    assert len(records) == 2


def test_recent_predictions_include_model(
    repository,
    db_session,
):
    student = create_student(db_session)

    created = create_prediction(
        db_session,
        student,
        "dropout",
    )

    prediction, model = repository.list_recent_predictions()[0]

    assert prediction.id == created.id
    assert model.id == created.model_id
    assert model.model_type == "dropout"


def test_empty_database_has_no_mock_predictions(repository):
    assert repository.includes_mock_predictions() is False


def test_mock_prediction_detection(repository, db_session):
    student = create_student(db_session)

    create_prediction(db_session, student, is_mock=True)

    assert repository.includes_mock_predictions() is True


def test_real_predictions_are_not_mock(repository, db_session):
    student = create_student(db_session)

    create_prediction(db_session, student, is_mock=False)

    assert repository.includes_mock_predictions() is False


def test_mixed_prediction_mock_detection(
    repository,
    db_session,
):
    student = create_student(db_session)

    create_prediction(db_session, student, is_mock=False)
    create_prediction(db_session, student, is_mock=True)

    assert repository.includes_mock_predictions() is True


def create_risk_prediction(
    session,
    student,
    risk_level,
    model_type="academic",
    created_at=None,
):
    prediction = create_prediction(
        session,
        student,
        model_type=model_type,
    )

    prediction.result = {
        **prediction.result,
        "risk_level": risk_level,
    }

    if created_at is not None:
        prediction.created_at = created_at

    session.flush()

    return prediction


@pytest.mark.parametrize(
    "model_type",
    ["academic", "dropout"],
)
def test_empty_risk_distribution(
    repository,
    model_type,
):
    distribution = repository.get_risk_distribution(
        model_type,
    )

    assert distribution.model_dump() == {
        "low": 0,
        "medium": 0,
        "high": 0,
        "unassessed": 0,
    }


@pytest.mark.parametrize(
    "model_type",
    ["academic", "dropout"],
)
def test_unassessed_students(
    repository,
    db_session,
    model_type,
):
    create_student(db_session)
    create_student(db_session)
    create_student(db_session, is_active=False)

    distribution = repository.get_risk_distribution(
        model_type,
    )

    assert distribution.unassessed == 2
    assert distribution.low == 0
    assert distribution.medium == 0
    assert distribution.high == 0


@pytest.mark.parametrize(
    "model_type",
    ["academic", "dropout"],
)
def test_all_risk_levels(
    repository,
    db_session,
    model_type,
):
    for risk_level in ("low", "medium", "high"):
        student = create_student(db_session)

        create_risk_prediction(
            db_session,
            student,
            risk_level,
            model_type,
        )

    create_student(db_session)

    distribution = repository.get_risk_distribution(
        model_type,
    )

    assert distribution.model_dump() == {
        "low": 1,
        "medium": 1,
        "high": 1,
        "unassessed": 1,
    }


@pytest.mark.parametrize(
    "model_type",
    ["academic", "dropout"],
)
def test_only_latest_prediction_counted(
    repository,
    db_session,
    model_type,
):
    student = create_student(db_session)

    now = datetime.now(UTC)

    for days_ago, risk_level in (
        (2, "low"),
        (1, "medium"),
        (0, "high"),
    ):
        create_risk_prediction(
            db_session,
            student,
            risk_level,
            model_type,
            created_at=now - timedelta(days=days_ago),
        )

    distribution = repository.get_risk_distribution(
        model_type,
    )

    assert distribution.model_dump() == {
        "low": 0,
        "medium": 0,
        "high": 1,
        "unassessed": 0,
    }


def test_academic_and_dropout_are_independent(
    repository,
    db_session,
):
    student = create_student(db_session)

    create_risk_prediction(
        db_session,
        student,
        "low",
        "academic",
    )

    create_risk_prediction(
        db_session,
        student,
        "high",
        "dropout",
    )

    academic = repository.get_risk_distribution(
        "academic",
    )

    dropout = repository.get_risk_distribution(
        "dropout",
    )

    assert academic.low == 1
    assert academic.high == 0

    assert dropout.low == 0
    assert dropout.high == 1


def test_other_prediction_type_is_unassessed(
    repository,
    db_session,
):
    student = create_student(db_session)

    create_risk_prediction(
        db_session,
        student,
        "high",
        "dropout",
    )

    distribution = repository.get_risk_distribution(
        "academic",
    )

    assert distribution.unassessed == 1
    assert distribution.high == 0


def test_inactive_students_excluded_from_risk(
    repository,
    db_session,
):
    active = create_student(db_session)

    inactive = create_student(
        db_session,
        is_active=False,
    )

    create_risk_prediction(
        db_session,
        active,
        "low",
    )

    create_risk_prediction(
        db_session,
        inactive,
        "high",
    )

    distribution = repository.get_risk_distribution(
        "academic",
    )

    assert distribution.low == 1
    assert distribution.high == 0
    assert distribution.unassessed == 0


def test_clustering_does_not_affect_risk(
    repository,
    db_session,
):
    student = create_student(db_session)

    create_prediction(
        db_session,
        student,
        "clustering",
    )

    for model_type in ("academic", "dropout"):
        distribution = repository.get_risk_distribution(
            model_type,
        )

        assert distribution.unassessed == 1
        assert distribution.low == 0
        assert distribution.medium == 0
        assert distribution.high == 0


def test_prediction_timestamp_tie_breaker(
    repository,
    db_session,
):
    student = create_student(db_session)

    now = datetime.now(UTC)

    first = create_risk_prediction(
        db_session,
        student,
        "low",
        created_at=now,
    )

    second = create_risk_prediction(
        db_session,
        student,
        "high",
        created_at=now,
    )

    expected = max(
        (first, second),
        key=lambda prediction: prediction.id,
    ).result["risk_level"]

    distribution = repository.get_risk_distribution(
        "academic",
    )

    assert getattr(distribution, expected) == 1
    assert distribution.low + distribution.high == 1


def test_latest_prediction_across_model_versions(
    repository,
    db_session,
):
    student = create_student(db_session)

    old_prediction = create_risk_prediction(
        db_session,
        student,
        "low",
        created_at=datetime.now(UTC) - timedelta(days=1),
    )

    models = MLModelRepository(db_session)

    old_model = models.get_by_id(
        old_prediction.model_id,
    )

    old_model.is_active = False

    new_model = models.get_or_register(
        ProviderMetadata(
            name=old_model.name,
            model_type="academic",
            version="0.2.0",
            is_mock=True,
        ),
    )

    predictions = PredictionRepository(db_session)

    new_prediction = predictions.create(
        student_id=student.id,
        model_id=new_model.id,
        input_features={"grade": 10.0},
        result={
            "risk_level": "high",
            "predicted_pass_rate": 0.3,
        },
    )

    new_prediction.created_at = datetime.now(UTC)

    db_session.flush()

    distribution = repository.get_risk_distribution(
        "academic",
    )

    assert distribution.high == 1
    assert distribution.low == 0


def test_retired_model_prediction_remains_eligible(
    repository,
    db_session,
):
    student = create_student(db_session)

    prediction = create_risk_prediction(
        db_session,
        student,
        "medium",
    )

    models = MLModelRepository(db_session)

    model = models.get_by_id(prediction.model_id)

    model.is_active = False

    db_session.flush()

    distribution = repository.get_risk_distribution(
        "academic",
    )

    assert distribution.medium == 1
    assert distribution.unassessed == 0


def test_missing_risk_level_is_unassessed(
    repository,
    db_session,
):
    student = create_student(db_session)

    prediction = create_prediction(
        db_session,
        student,
    )

    prediction.result = {
        "predicted_pass_rate": 0.65,
    }

    db_session.flush()

    distribution = repository.get_risk_distribution(
        "academic",
    )

    assert distribution.unassessed == 1


def test_unknown_risk_level_is_unassessed(
    repository,
    db_session,
):
    student = create_student(db_session)

    create_risk_prediction(
        db_session,
        student,
        "unknown",
    )

    distribution = repository.get_risk_distribution(
        "academic",
    )

    assert distribution.unassessed == 1


@pytest.mark.parametrize(
    "model_type",
    ["academic", "dropout"],
)
def test_risk_distribution_matches_active_students(
    repository,
    db_session,
    model_type,
):
    for risk_level in ("low", "medium", "high"):
        student = create_student(db_session)

        create_risk_prediction(
            db_session,
            student,
            risk_level,
            model_type,
        )

    create_student(db_session)
    create_student(db_session)
    create_student(db_session, is_active=False)

    distribution = repository.get_risk_distribution(
        model_type,
    )

    statistics = repository.get_student_statistics()

    assert (
        distribution.low + distribution.medium + distribution.high + distribution.unassessed
    ) == statistics.active_students

    assert statistics.active_students == 5
