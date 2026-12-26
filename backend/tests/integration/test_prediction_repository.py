from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.ml.contracts import ProviderMetadata
from app.models.student import Student
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository


@pytest.fixture
def repository(db_session):
    return PredictionRepository(db_session)


@pytest.fixture
def student(db_session):
    student = Student(
        student_code=f"TEST-{uuid4().hex}",
    )

    db_session.add(student)
    db_session.flush()

    return student


@pytest.fixture
def models(db_session):
    repository = MLModelRepository(db_session)

    return {
        model_type: repository.get_or_register(
            ProviderMetadata(
                name=f"Test {model_type} {uuid4().hex}",
                model_type=model_type,
                version="0.1.0",
                is_mock=True,
            ),
        )
        for model_type in (
            "academic",
            "dropout",
            "clustering",
        )
    }


def create_prediction(
    repository,
    student,
    model,
    result=None,
    explanation=None,
):
    return repository.create(
        student_id=student.id,
        model_id=model.id,
        input_features={
            "grade": 12.5,
            "approved": 4,
        },
        result=(result if result is not None else {"risk_level": "medium"}),
        explanation=explanation,
    )


def test_create_prediction(
    repository,
    student,
    models,
) -> None:
    prediction = create_prediction(
        repository,
        student,
        models["academic"],
        result={
            "risk_level": "medium",
            "predicted_pass_rate": 0.65,
        },
    )

    assert prediction.id is not None
    assert prediction.student_id == student.id
    assert prediction.model_id == models["academic"].id
    assert prediction.created_at is not None

    assert prediction.result == {
        "risk_level": "medium",
        "predicted_pass_rate": 0.65,
    }


def test_input_features_are_persisted(
    repository,
    student,
    models,
) -> None:
    prediction = create_prediction(
        repository,
        student,
        models["academic"],
    )

    assert prediction.input_features == {
        "grade": 12.5,
        "approved": 4,
    }


def test_prediction_with_explanation(
    repository,
    student,
    models,
    db_session,
) -> None:
    explanation = {
        "method": "mock",
        "output_label": "dropout_probability",
        "output_space": "probability",
        "base_value": 0.5,
        "features": [
            {
                "feature": "grade",
                "value": 12.5,
                "contribution": 0.32,
            },
        ],
    }

    prediction = create_prediction(
        repository,
        student,
        models["dropout"],
        result={
            "risk_level": "high",
            "dropout_probability": 0.82,
            "predicted_class": "dropout",
        },
        explanation=explanation,
    )

    prediction_id = prediction.id

    db_session.expire_all()

    retrieved = repository.get_by_id(prediction_id)

    assert retrieved is not None
    assert retrieved.explanation == explanation


def test_prediction_without_explanation(
    repository,
    student,
    models,
) -> None:
    prediction = create_prediction(
        repository,
        student,
        models["academic"],
    )

    assert prediction.explanation is None


def test_get_prediction_by_id(
    repository,
    student,
    models,
) -> None:
    prediction = create_prediction(
        repository,
        student,
        models["academic"],
    )

    retrieved = repository.get_by_id(prediction.id)

    assert retrieved is not None
    assert retrieved.id == prediction.id


def test_get_missing_prediction(
    repository,
) -> None:
    assert repository.get_by_id(uuid4()) is None


def test_get_prediction_with_model(
    repository,
    student,
    models,
) -> None:
    prediction = create_prediction(
        repository,
        student,
        models["academic"],
    )

    retrieved = repository.get_with_model(
        prediction.id,
    )

    assert retrieved is not None

    stored_prediction, model = retrieved

    assert stored_prediction.id == prediction.id
    assert model.id == models["academic"].id
    assert model.model_type == "academic"
    assert model.is_mock is True


def test_get_missing_prediction_with_model(
    repository,
) -> None:
    assert repository.get_with_model(uuid4()) is None


def test_list_student_predictions(
    repository,
    student,
    models,
) -> None:
    academic = create_prediction(
        repository,
        student,
        models["academic"],
    )

    dropout = create_prediction(
        repository,
        student,
        models["dropout"],
    )

    predictions = repository.list_by_student(
        student.id,
    )

    assert {prediction.id for prediction, _ in predictions} == {academic.id, dropout.id}


def test_empty_prediction_history(
    repository,
    student,
) -> None:
    assert (
        repository.list_by_student(
            student.id,
        )
        == []
    )


def test_prediction_history_is_student_specific(
    repository,
    student,
    models,
    db_session,
) -> None:
    another_student = Student(
        student_code=f"TEST-{uuid4().hex}",
    )

    db_session.add(another_student)
    db_session.flush()

    first = create_prediction(
        repository,
        student,
        models["academic"],
    )

    create_prediction(
        repository,
        another_student,
        models["academic"],
    )

    predictions = repository.list_by_student(
        student.id,
    )

    assert len(predictions) == 1
    assert predictions[0][0].id == first.id


def test_filter_predictions_by_model_type(
    repository,
    student,
    models,
) -> None:
    academic = create_prediction(
        repository,
        student,
        models["academic"],
    )

    create_prediction(
        repository,
        student,
        models["dropout"],
    )

    predictions = repository.list_by_student(
        student.id,
        model_type="academic",
    )

    assert len(predictions) == 1
    assert predictions[0][0].id == academic.id
    assert predictions[0][1].model_type == "academic"


def test_prediction_history_newest_first(
    repository,
    student,
    models,
    db_session,
) -> None:
    older = create_prediction(
        repository,
        student,
        models["academic"],
    )

    newer = create_prediction(
        repository,
        student,
        models["academic"],
    )

    now = datetime.now(UTC)

    older.created_at = now - timedelta(days=1)
    newer.created_at = now

    db_session.flush()

    predictions = repository.list_by_student(
        student.id,
    )

    assert [prediction.id for prediction, _ in predictions] == [newer.id, older.id]


def test_prediction_history_pagination(
    repository,
    student,
    models,
) -> None:
    for _ in range(5):
        create_prediction(
            repository,
            student,
            models["academic"],
        )

    first_page = repository.list_by_student(
        student.id,
        offset=0,
        limit=2,
    )

    second_page = repository.list_by_student(
        student.id,
        offset=2,
        limit=2,
    )

    third_page = repository.list_by_student(
        student.id,
        offset=4,
        limit=2,
    )

    assert len(first_page) == 2
    assert len(second_page) == 2
    assert len(third_page) == 1

    prediction_ids = {prediction.id for prediction, _ in (first_page + second_page + third_page)}

    assert len(prediction_ids) == 5


def test_count_student_predictions(
    repository,
    student,
    models,
) -> None:
    for _ in range(3):
        create_prediction(
            repository,
            student,
            models["academic"],
        )

    assert (
        repository.count_by_student(
            student.id,
        )
        == 3
    )


def test_count_predictions_by_model_type(
    repository,
    student,
    models,
) -> None:
    create_prediction(
        repository,
        student,
        models["academic"],
    )

    create_prediction(
        repository,
        student,
        models["dropout"],
    )

    assert (
        repository.count_by_student(
            student.id,
            model_type="academic",
        )
        == 1
    )

    assert (
        repository.count_by_student(
            student.id,
            model_type="clustering",
        )
        == 0
    )


def test_count_empty_prediction_history(
    repository,
    student,
) -> None:
    assert (
        repository.count_by_student(
            student.id,
        )
        == 0
    )


def test_get_latest_prediction_by_type(
    repository,
    student,
    models,
    db_session,
) -> None:
    older = create_prediction(
        repository,
        student,
        models["academic"],
    )

    newer = create_prediction(
        repository,
        student,
        models["academic"],
    )

    dropout = create_prediction(
        repository,
        student,
        models["dropout"],
    )

    now = datetime.now(UTC)

    older.created_at = now - timedelta(days=2)
    newer.created_at = now - timedelta(days=1)
    dropout.created_at = now

    db_session.flush()

    retrieved = repository.get_latest_by_student(
        student.id,
        model_type="academic",
    )

    assert retrieved is not None
    assert retrieved[0].id == newer.id
    assert retrieved[1].model_type == "academic"


def test_get_latest_missing_prediction(
    repository,
    student,
) -> None:
    assert (
        repository.get_latest_by_student(
            student.id,
            model_type="academic",
        )
        is None
    )


def test_clustering_prediction_persistence(
    repository,
    student,
    models,
    db_session,
) -> None:
    result = {
        "cluster_id": 0,
        "label": "High Academic Engagement",
        "characteristics": {
            "engagement_level": "high",
        },
    }

    prediction = create_prediction(
        repository,
        student,
        models["clustering"],
        result=result,
    )

    prediction_id = prediction.id

    db_session.expire_all()

    retrieved = repository.get_with_model(
        prediction_id,
    )

    assert retrieved is not None
    assert retrieved[0].result == result
    assert retrieved[0].explanation is None
    assert retrieved[1].model_type == "clustering"


def test_historical_prediction_with_inactive_model(
    repository,
    student,
    models,
    db_session,
) -> None:
    model = models["academic"]

    prediction = create_prediction(
        repository,
        student,
        model,
    )

    model.is_active = False

    db_session.flush()

    retrieved = repository.get_with_model(
        prediction.id,
    )

    assert retrieved is not None
    assert retrieved[0].id == prediction.id
    assert retrieved[1].is_active is False
