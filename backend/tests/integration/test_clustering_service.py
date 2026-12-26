from uuid import uuid4

import pytest

from app.core.config import Settings
from app.core.exceptions import (
    BadRequestError,
    NotFoundError,
    ServiceUnavailableError,
)
from app.ml.contracts import ClusterAssignment
from app.ml.registry import create_provider_registry
from app.models.student import Student
from app.schemas.common import PaginationParams
from app.schemas.prediction import PredictionRequest
from app.services.prediction import PredictionService
from app.services.prediction_query import PredictionQueryService


@pytest.fixture
def providers():
    return create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )


@pytest.fixture
def service(db_session, providers):
    return PredictionService(
        session=db_session,
        providers=providers,
    )


@pytest.fixture
def student(db_session):
    student = Student(
        student_code=f"TEST-{uuid4().hex}",
    )

    db_session.add(student)
    db_session.commit()

    return student


@pytest.fixture
def request_data(student):
    return PredictionRequest(
        student_id=student.id,
        features={
            "curricular_units_enrolled": 6,
            "curricular_units_approved": 4,
            "curricular_units_grade": 12.5,
        },
    )


def test_clustering_prediction(
    service,
    request_data,
):
    response = service.predict_clustering(
        request_data,
    )

    assignment = ClusterAssignment.model_validate(
        response.result,
    )

    assert response.student_id == request_data.student_id
    assert response.model.model_type == "clustering"
    assert response.model.is_mock is True
    assert response.model.version == "0.1.0"
    assert assignment.cluster_id == 0
    assert assignment.label == "High Academic Engagement"


def test_clustering_assignment_is_persisted(
    service,
    request_data,
    db_session,
):
    response = service.predict_clustering(
        request_data,
    )

    db_session.expire_all()

    stored = service.predictions.get_by_id(
        response.id,
    )

    assert stored is not None
    assert stored.student_id == request_data.student_id
    assert stored.model_id == response.model.id
    assert stored.result == response.result


def test_clustering_input_snapshot(
    service,
    request_data,
):
    response = service.predict_clustering(
        request_data,
    )

    stored = service.predictions.get_by_id(
        response.id,
    )

    assert stored is not None
    assert stored.input_features == request_data.features
    assert response.input_features == request_data.features


def test_clustering_has_no_explanation(
    service,
    request_data,
):
    response = service.predict_clustering(
        request_data,
    )

    stored = service.predictions.get_by_id(
        response.id,
    )

    assert stored is not None
    assert stored.explanation is None
    assert response.explanation_available is False


def test_clustering_missing_student(service):
    request = PredictionRequest(
        student_id=uuid4(),
        features={"grade": 12.5},
    )

    with pytest.raises(NotFoundError) as exc:
        service.predict_clustering(request)

    assert exc.value.code == "STUDENT_NOT_FOUND"


def test_clustering_inactive_student(
    service,
    student,
    request_data,
    db_session,
):
    student.is_active = False
    db_session.commit()

    with pytest.raises(BadRequestError) as exc:
        service.predict_clustering(request_data)

    assert exc.value.code == "STUDENT_INACTIVE"


def test_clustering_inactive_model(
    service,
    providers,
    request_data,
    db_session,
):
    model = service.models.get_or_register(
        providers.clustering.metadata,
    )

    model.is_active = False
    db_session.commit()

    with pytest.raises(ServiceUnavailableError) as exc:
        service.predict_clustering(request_data)

    assert exc.value.code == "ML_MODEL_INACTIVE"


def test_clustering_model_registration_reused(
    service,
    request_data,
):
    first = service.predict_clustering(request_data)
    second = service.predict_clustering(request_data)

    assert first.model.id == second.model.id


def test_clustering_preserves_history(
    service,
    request_data,
):
    first = service.predict_clustering(request_data)
    second = service.predict_clustering(request_data)

    assert first.id != second.id
    assert first.result == second.result

    assert (
        service.predictions.count_by_student(
            student_id=request_data.student_id,
            model_type="clustering",
        )
        == 2
    )


def test_clustering_inference_failure_rolls_back(
    service,
    providers,
    request_data,
    monkeypatch,
):
    def failing_prediction(features):
        raise RuntimeError("Simulated clustering failure")

    monkeypatch.setattr(
        providers.clustering,
        "predict",
        failing_prediction,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated clustering failure",
    ):
        service.predict_clustering(request_data)

    assert (
        service.predictions.count_by_student(
            request_data.student_id,
        )
        == 0
    )

    metadata = providers.clustering.metadata

    assert (
        service.models.get_by_name_and_version(
            metadata.name,
            metadata.version,
        )
        is None
    )


def test_clustering_persistence_failure_rolls_back(
    service,
    providers,
    request_data,
    monkeypatch,
):
    original_create = service.predictions.create

    def failing_create(*args, **kwargs):
        original_create(*args, **kwargs)
        raise RuntimeError("Simulated persistence failure")

    monkeypatch.setattr(
        service.predictions,
        "create",
        failing_create,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated persistence failure",
    ):
        service.predict_clustering(request_data)

    assert (
        service.predictions.count_by_student(
            request_data.student_id,
        )
        == 0
    )

    metadata = providers.clustering.metadata

    assert (
        service.models.get_by_name_and_version(
            metadata.name,
            metadata.version,
        )
        is None
    )


def test_clustering_provider_cannot_mutate_input(
    service,
    providers,
    request_data,
    monkeypatch,
):
    original_predict = providers.clustering.predict
    original_features = request_data.features.copy()

    def mutating_predict(features):
        result = original_predict(features)
        features["unexpected_feature"] = 100
        return result

    monkeypatch.setattr(
        providers.clustering,
        "predict",
        mutating_predict,
    )

    response = service.predict_clustering(request_data)

    assert request_data.features == original_features
    assert response.input_features == original_features

    stored = service.predictions.get_by_id(response.id)

    assert stored is not None
    assert stored.input_features == original_features


def test_clustering_assignment_retrieval(
    service,
    request_data,
    db_session,
):
    created = service.predict_clustering(request_data)

    query_service = PredictionQueryService(db_session)

    retrieved = query_service.get_prediction(
        created.id,
    )

    assert retrieved == created


def test_clustering_history_filter(
    service,
    request_data,
    db_session,
):
    service.predict_academic(request_data)
    service.predict_dropout(request_data)

    clustering = service.predict_clustering(
        request_data,
    )

    query_service = PredictionQueryService(db_session)

    history = query_service.list_student_predictions(
        student_id=request_data.student_id,
        pagination=PaginationParams(),
        model_type="clustering",
    )

    assert history.pagination.total_items == 1
    assert len(history.items) == 1
    assert history.items[0].id == clustering.id


def test_clustering_explanation_not_found(
    service,
    request_data,
    db_session,
):
    created = service.predict_clustering(request_data)

    query_service = PredictionQueryService(db_session)

    with pytest.raises(NotFoundError) as exc:
        query_service.get_explanation(created.id)

    assert exc.value.code == "EXPLANATION_NOT_FOUND"


def test_all_prediction_types_coexist(
    service,
    request_data,
    db_session,
):
    academic = service.predict_academic(request_data)
    dropout = service.predict_dropout(request_data)
    clustering = service.predict_clustering(request_data)

    query_service = PredictionQueryService(db_session)

    history = query_service.list_student_predictions(
        student_id=request_data.student_id,
        pagination=PaginationParams(),
    )

    assert history.pagination.total_items == 3

    assert {item.model.model_type for item in history.items} == {
        "academic",
        "dropout",
        "clustering",
    }

    assert (
        len(
            {
                academic.model.id,
                dropout.model.id,
                clustering.model.id,
            }
        )
        == 3
    )
