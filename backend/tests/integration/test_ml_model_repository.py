from uuid import uuid4

import pytest

from app.ml.contracts import ProviderMetadata
from app.repositories.ml_model import MLModelRepository


@pytest.fixture
def repository(db_session):
    return MLModelRepository(db_session)


@pytest.fixture
def metadata():
    return ProviderMetadata(
        name=f"Test Model {uuid4().hex}",
        model_type="academic",
        version="0.1.0",
        is_mock=True,
    )


def test_register_model(
    repository,
    metadata,
) -> None:
    model = repository.get_or_register(metadata)

    assert model.id is not None
    assert model.name == metadata.name
    assert model.version == metadata.version
    assert model.model_type == "academic"
    assert model.is_mock is True
    assert model.is_active is True


def test_get_model_by_id(
    repository,
    metadata,
) -> None:
    model = repository.get_or_register(metadata)

    retrieved = repository.get_by_id(model.id)

    assert retrieved is not None
    assert retrieved.id == model.id


def test_get_missing_model_by_id(
    repository,
) -> None:
    assert repository.get_by_id(uuid4()) is None


def test_get_model_by_name_and_version(
    repository,
    metadata,
) -> None:
    model = repository.get_or_register(metadata)

    retrieved = repository.get_by_name_and_version(
        metadata.name,
        metadata.version,
    )

    assert retrieved is not None
    assert retrieved.id == model.id


def test_get_missing_model_by_name_and_version(
    repository,
) -> None:
    assert (
        repository.get_by_name_and_version(
            uuid4().hex,
            "0.1.0",
        )
        is None
    )


def test_registration_is_idempotent(
    repository,
    metadata,
) -> None:
    first = repository.get_or_register(metadata)
    second = repository.get_or_register(metadata)

    assert first.id == second.id


def test_different_versions_have_different_ids(
    repository,
    metadata,
) -> None:
    first = repository.get_or_register(metadata)

    updated_metadata = metadata.model_copy(
        update={"version": "0.2.0"},
    )

    second = repository.get_or_register(
        updated_metadata,
    )

    assert first.id != second.id
    assert first.name == second.name
    assert first.version != second.version


def test_registration_rejects_model_type_mismatch(
    repository,
    metadata,
) -> None:
    repository.get_or_register(metadata)

    conflicting_metadata = metadata.model_copy(
        update={"model_type": "dropout"},
    )

    with pytest.raises(
        RuntimeError,
        match="metadata does not match",
    ):
        repository.get_or_register(
            conflicting_metadata,
        )


def test_registration_rejects_mock_status_mismatch(
    repository,
    metadata,
) -> None:
    repository.get_or_register(metadata)

    conflicting_metadata = metadata.model_copy(
        update={"is_mock": False},
    )

    with pytest.raises(
        RuntimeError,
        match="metadata does not match",
    ):
        repository.get_or_register(
            conflicting_metadata,
        )


def test_registration_preserves_inactive_status(
    repository,
    metadata,
    db_session,
) -> None:
    model = repository.get_or_register(metadata)

    model.is_active = False
    db_session.flush()

    retrieved = repository.get_or_register(metadata)

    assert retrieved.id == model.id
    assert retrieved.is_active is False


def test_list_models(
    repository,
    metadata,
) -> None:
    model = repository.get_or_register(metadata)

    models = repository.list_models()

    assert model.id in {item.id for item in models}


def test_list_models_by_type(
    repository,
    metadata,
) -> None:
    academic = repository.get_or_register(metadata)

    dropout = repository.get_or_register(
        ProviderMetadata(
            name=f"Dropout {uuid4().hex}",
            model_type="dropout",
            version="0.1.0",
            is_mock=True,
        ),
    )

    models = repository.list_models(
        model_type="academic",
    )

    model_ids = {item.id for item in models}

    assert academic.id in model_ids
    assert dropout.id not in model_ids

    assert all(item.model_type == "academic" for item in models)


def test_list_models_by_active_status(
    repository,
    metadata,
    db_session,
) -> None:
    active = repository.get_or_register(metadata)

    inactive = repository.get_or_register(
        metadata.model_copy(
            update={"version": "0.2.0"},
        ),
    )

    inactive.is_active = False
    db_session.flush()

    active_models = repository.list_models(
        is_active=True,
    )

    inactive_models = repository.list_models(
        is_active=False,
    )

    assert active.id in {item.id for item in active_models}

    assert inactive.id not in {item.id for item in active_models}

    assert inactive.id in {item.id for item in inactive_models}


def test_list_models_with_combined_filters(
    repository,
    metadata,
) -> None:
    model = repository.get_or_register(metadata)

    models = repository.list_models(
        model_type="academic",
        is_active=True,
    )

    assert model.id in {item.id for item in models}

    assert all(item.model_type == "academic" and item.is_active for item in models)
