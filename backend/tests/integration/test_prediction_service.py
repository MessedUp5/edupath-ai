from uuid import uuid4

import pytest

from app.core.config import Settings
from app.core.exceptions import (
    BadRequestError,
    NotFoundError,
    ServiceUnavailableError,
)
from app.ml.registry import create_provider_registry
from app.models.student import Student
from app.schemas.prediction import (
    AcademicPredictionResponse,
    DropoutPredictionResponse,
    PredictionRequest,
)
from app.services.prediction import PredictionService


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


def test_academic_prediction(
    service,
    request_data,
) -> None:
    response = service.predict_academic(request_data)

    assert isinstance(
        response,
        AcademicPredictionResponse,
    )

    assert response.student_id == request_data.student_id
    assert response.model.model_type == "academic"
    assert response.model.is_mock is True
    assert response.result.predicted_pass_rate == 0.6488
    assert response.result.risk_level == "medium"
    assert response.explanation_available is True


def test_dropout_prediction(
    service,
    request_data,
) -> None:
    response = service.predict_dropout(request_data)

    assert isinstance(
        response,
        DropoutPredictionResponse,
    )

    assert response.student_id == request_data.student_id
    assert response.model.model_type == "dropout"
    assert response.model.is_mock is True
    assert response.result.dropout_probability == 0.9066
    assert response.result.risk_level == "high"
    assert response.result.predicted_class == "dropout"
    assert response.explanation_available is True


@pytest.mark.parametrize(
    "method",
    ["predict_academic", "predict_dropout"],
)
def test_prediction_is_persisted(
    service,
    request_data,
    db_session,
    method,
) -> None:
    response = getattr(service, method)(request_data)

    db_session.expire_all()

    stored = service.predictions.get_by_id(response.id)

    assert stored is not None
    assert stored.student_id == request_data.student_id
    assert stored.model_id == response.model.id
    assert stored.result == response.result.model_dump(
        mode="json",
    )


@pytest.mark.parametrize(
    "method",
    ["predict_academic", "predict_dropout"],
)
def test_input_snapshot_is_persisted(
    service,
    request_data,
    method,
) -> None:
    response = getattr(service, method)(request_data)

    stored = service.predictions.get_by_id(response.id)

    assert stored is not None
    assert stored.input_features == request_data.features
    assert response.input_features == request_data.features


@pytest.mark.parametrize(
    "method",
    ["predict_academic", "predict_dropout"],
)
def test_explanation_is_persisted(
    service,
    request_data,
    method,
) -> None:
    response = getattr(service, method)(request_data)

    stored = service.predictions.get_by_id(response.id)

    assert stored is not None
    assert stored.explanation is not None
    assert stored.explanation["method"] == "mock"
    assert stored.explanation["output_space"] == "probability"
    assert len(stored.explanation["features"]) == 3


@pytest.mark.parametrize(
    "method",
    ["predict_academic", "predict_dropout"],
)
def test_missing_student(
    service,
    method,
) -> None:
    request = PredictionRequest(
        student_id=uuid4(),
        features={"grade": 12.5},
    )

    with pytest.raises(NotFoundError) as exc:
        getattr(service, method)(request)

    assert exc.value.code == "STUDENT_NOT_FOUND"
    assert exc.value.status_code == 404


@pytest.mark.parametrize(
    "method",
    ["predict_academic", "predict_dropout"],
)
def test_inactive_student(
    service,
    request_data,
    student,
    db_session,
    method,
) -> None:
    student.is_active = False
    db_session.commit()

    with pytest.raises(BadRequestError) as exc:
        getattr(service, method)(request_data)

    assert exc.value.code == "STUDENT_INACTIVE"
    assert exc.value.status_code == 400


@pytest.mark.parametrize(
    ("method", "provider_name"),
    [
        ("predict_academic", "academic"),
        ("predict_dropout", "dropout"),
    ],
)
def test_inactive_model(
    service,
    providers,
    request_data,
    db_session,
    method,
    provider_name,
) -> None:
    provider = getattr(providers, provider_name)

    model = service.models.get_or_register(
        provider.metadata,
    )

    model.is_active = False
    db_session.commit()

    with pytest.raises(ServiceUnavailableError) as exc:
        getattr(service, method)(request_data)

    assert exc.value.code == "ML_MODEL_INACTIVE"
    assert exc.value.status_code == 503


def test_model_registration_is_reused(
    service,
    request_data,
) -> None:
    first = service.predict_academic(request_data)
    second = service.predict_academic(request_data)

    assert first.model.id == second.model.id


def test_repeated_predictions_create_history(
    service,
    request_data,
) -> None:
    first = service.predict_academic(request_data)
    second = service.predict_academic(request_data)

    assert first.id != second.id
    assert first.result == second.result

    assert (
        service.predictions.count_by_student(
            request_data.student_id,
        )
        == 2
    )


def test_different_providers_use_different_models(
    service,
    request_data,
) -> None:
    academic = service.predict_academic(request_data)
    dropout = service.predict_dropout(request_data)

    assert academic.model.id != dropout.model.id

    assert (
        service.predictions.count_by_student(
            request_data.student_id,
        )
        == 2
    )


@pytest.mark.parametrize(
    ("method", "provider_name"),
    [
        ("predict_academic", "academic"),
        ("predict_dropout", "dropout"),
    ],
)
def test_inference_failure_rolls_back(
    service,
    providers,
    request_data,
    monkeypatch,
    method,
    provider_name,
) -> None:
    provider = getattr(providers, provider_name)

    def failing_prediction(features):
        raise RuntimeError("Simulated inference failure")

    monkeypatch.setattr(
        provider,
        "predict",
        failing_prediction,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated inference failure",
    ):
        getattr(service, method)(request_data)

    assert (
        service.predictions.count_by_student(
            request_data.student_id,
        )
        == 0
    )

    assert (
        service.models.get_by_name_and_version(
            provider.metadata.name,
            provider.metadata.version,
        )
        is None
    )


def test_persistence_failure_rolls_back(
    service,
    request_data,
    providers,
    monkeypatch,
) -> None:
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
        service.predict_academic(request_data)

    assert (
        service.predictions.count_by_student(
            request_data.student_id,
        )
        == 0
    )

    metadata = providers.academic.metadata

    assert (
        service.models.get_by_name_and_version(
            metadata.name,
            metadata.version,
        )
        is None
    )


def test_provider_cannot_mutate_input_snapshot(
    service,
    request_data,
    providers,
    monkeypatch,
) -> None:
    original_predict = providers.academic.predict
    original_features = request_data.features.copy()

    def mutating_predict(features):
        result = original_predict(features)
        features["unexpected_feature"] = 100
        return result

    monkeypatch.setattr(
        providers.academic,
        "predict",
        mutating_predict,
    )

    response = service.predict_academic(request_data)

    assert request_data.features == original_features
    assert response.input_features == original_features

    stored = service.predictions.get_by_id(response.id)

    assert stored is not None
    assert stored.input_features == original_features
