from unittest.mock import patch

import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.ml.registry import create_provider_registry
from app.models.academic_record import AcademicRecord
from app.models.prediction import Prediction
from app.models.student import Student
from app.repositories.ml_model import MLModelRepository
from app.services.model_initialization import (
    ModelInitializationService,
)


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
    return ModelInitializationService(
        session=db_session,
        providers=providers,
    )


def test_initialize_all_models(service, db_session):
    models = service.initialize_models()

    assert len(models) == 3

    assert {model.model_type for model in models} == {
        "academic",
        "dropout",
        "clustering",
    }

    assert (
        len(
            MLModelRepository(db_session).list_models(),
        )
        == 3
    )


def test_initialized_models_are_mock(service):
    models = service.initialize_models()

    assert all(model.is_mock for model in models)


def test_initialized_model_versions(service):
    models = service.initialize_models()

    assert all(model.version == "0.1.0" for model in models)


def test_initialization_is_idempotent(
    service,
    db_session,
):
    first = service.initialize_models()
    second = service.initialize_models()

    assert {model.id for model in first} == {model.id for model in second}

    assert (
        len(
            MLModelRepository(db_session).list_models(),
        )
        == 3
    )


def test_existing_model_is_preserved(
    service,
    db_session,
    providers,
):
    repository = MLModelRepository(db_session)

    existing = repository.get_or_register(
        providers.academic.metadata,
    )

    existing_id = existing.id
    existing.description = "Existing model description"

    db_session.commit()

    models = service.initialize_models()

    academic = next(model for model in models if model.model_type == "academic")

    assert academic.id == existing_id

    stored = repository.get_by_id(existing_id)

    assert stored.description == ("Existing model description")


def test_inactive_model_is_not_reactivated(
    service,
    db_session,
    providers,
):
    repository = MLModelRepository(db_session)

    model = repository.get_or_register(
        providers.dropout.metadata,
    )

    model_id = model.id
    model.is_active = False

    db_session.commit()

    with pytest.raises(ServiceUnavailableError) as exc:
        service.initialize_models()

    assert exc.value.code == "ML_MODEL_INACTIVE"

    stored = repository.get_by_id(model_id)

    assert stored.is_active is False

    assert len(repository.list_models()) == 1


def test_initialization_does_not_create_students(
    service,
    db_session,
):
    service.initialize_models()

    count = db_session.scalar(
        select(func.count()).select_from(Student),
    )

    assert count == 0


def test_initialization_does_not_create_academic_records(
    service,
    db_session,
):
    service.initialize_models()

    count = db_session.scalar(
        select(func.count()).select_from(AcademicRecord),
    )

    assert count == 0


def test_initialization_does_not_create_predictions(
    service,
    db_session,
):
    service.initialize_models()

    count = db_session.scalar(
        select(func.count()).select_from(Prediction),
    )

    assert count == 0


def test_initialization_does_not_execute_inference(
    service,
    providers,
):
    with (
        patch.object(
            providers.academic,
            "predict",
            side_effect=AssertionError("Unexpected inference"),
        ),
        patch.object(
            providers.dropout,
            "predict",
            side_effect=AssertionError("Unexpected inference"),
        ),
        patch.object(
            providers.clustering,
            "predict",
            side_effect=AssertionError("Unexpected inference"),
        ),
    ):
        models = service.initialize_models()

    assert len(models) == 3


def test_initialization_rolls_back_on_failure(
    service,
    db_session,
    monkeypatch,
):
    original = service.repository.get_or_register

    def failing_registration(metadata):
        if metadata.model_type == "dropout":
            raise RuntimeError("Simulated registration failure")

        return original(metadata)

    monkeypatch.setattr(
        service.repository,
        "get_or_register",
        failing_registration,
    )

    with pytest.raises(RuntimeError):
        service.initialize_models()

    assert service.repository.list_models() == []
