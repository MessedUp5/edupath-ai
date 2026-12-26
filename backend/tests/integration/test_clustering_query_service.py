from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.core.exceptions import (
    NotFoundError,
    ServiceUnavailableError,
)
from app.ml.contracts import ProviderMetadata
from app.ml.providers.mock_clustering import MockClusteringProvider
from app.models.student import Student
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository
from app.schemas.clustering import ClusterDistributionResponse
from app.schemas.common import PaginationParams
from app.schemas.student import StudentListResponse
from app.services.clustering import ClusteringService


@pytest.fixture
def provider():
    return MockClusteringProvider()


@pytest.fixture
def service(db_session, provider):
    return ClusteringService(
        session=db_session,
        provider=provider,
    )


@pytest.fixture
def model(db_session, provider):
    return MLModelRepository(db_session).get_or_register(
        provider.metadata,
    )


def create_student(session, is_active=True):
    student = Student(
        student_code=f"TEST-{uuid4().hex}",
        is_active=is_active,
    )

    session.add(student)
    session.flush()

    return student


def create_assignment(
    session,
    student,
    model,
    cluster_id=0,
    created_at=None,
):
    prediction = PredictionRepository(session).create(
        student_id=student.id,
        model_id=model.id,
        input_features={"grade": 12.5},
        result={
            "cluster_id": cluster_id,
            "label": f"Cluster {cluster_id}",
            "characteristics": {},
        },
    )

    if created_at is not None:
        prediction.created_at = created_at
        session.flush()

    return prediction


def test_unregistered_model(service):
    with pytest.raises(ServiceUnavailableError) as exc:
        service.get_distribution()

    assert exc.value.code == ("CLUSTERING_MODEL_NOT_REGISTERED")


def test_unregistered_model_does_not_get_created(
    service,
    db_session,
):
    with pytest.raises(ServiceUnavailableError):
        service.get_distribution()

    assert (
        MLModelRepository(
            db_session,
        ).list_models()
        == []
    )


def test_inactive_model(
    service,
    db_session,
    model,
):
    model.is_active = False
    db_session.flush()

    with pytest.raises(ServiceUnavailableError) as exc:
        service.get_distribution()

    assert exc.value.code == "ML_MODEL_INACTIVE"


def test_model_metadata_mismatch(
    service,
    db_session,
    model,
):
    model.is_mock = False
    db_session.flush()

    with pytest.raises(ServiceUnavailableError) as exc:
        service.get_distribution()

    assert exc.value.code == ("CLUSTERING_MODEL_METADATA_MISMATCH")


def test_empty_distribution(
    service,
    provider,
    model,
):
    distribution = service.get_distribution()

    assert distribution.total_students == 0

    assert len(distribution.clusters) == len(
        provider.get_clusters(),
    )

    assert all(cluster.student_count == 0 for cluster in distribution.clusters)


def test_distribution_uses_provider_definitions(
    service,
    provider,
    model,
):
    distribution = service.get_distribution()

    definitions = {cluster.cluster_id: cluster for cluster in provider.get_clusters()}

    for cluster in distribution.clusters:
        definition = definitions[cluster.cluster_id]

        assert cluster.label == definition.label
        assert cluster.description == definition.description
        assert cluster.characteristics == definition.characteristics


def test_distribution_model_metadata(
    service,
    provider,
    model,
):
    distribution = service.get_distribution()

    assert distribution.model.id == model.id
    assert distribution.model.name == provider.metadata.name
    assert distribution.model.version == provider.metadata.version
    assert distribution.model.model_type == "clustering"
    assert distribution.model.is_mock is True


def test_distribution_counts(
    service,
    db_session,
    model,
):
    for cluster_id in (0, 0, 1, 2, 2):
        student = create_student(db_session)

        create_assignment(
            db_session,
            student,
            model,
            cluster_id,
        )

    distribution = service.get_distribution()

    assert distribution.total_students == 5

    assert {cluster.cluster_id: cluster.student_count for cluster in distribution.clusters} == {
        0: 2,
        1: 1,
        2: 2,
    }


def test_distribution_includes_empty_clusters(
    service,
    db_session,
    model,
):
    student = create_student(db_session)

    create_assignment(db_session, student, model, 0)

    distribution = service.get_distribution()

    assert {cluster.cluster_id: cluster.student_count for cluster in distribution.clusters} == {
        0: 1,
        1: 0,
        2: 0,
    }


def test_distribution_excludes_inactive_students(
    service,
    db_session,
    model,
):
    active = create_student(db_session)
    inactive = create_student(
        db_session,
        is_active=False,
    )

    create_assignment(db_session, active, model, 0)
    create_assignment(db_session, inactive, model, 0)

    distribution = service.get_distribution()

    assert distribution.total_students == 1


def test_distribution_excludes_unknown_assignments(
    service,
    db_session,
    model,
):
    student = create_student(db_session)

    create_assignment(db_session, student, model, 999)

    distribution = service.get_distribution()

    assert distribution.total_students == 0

    assert all(cluster.student_count == 0 for cluster in distribution.clusters)


def test_distribution_latest_assignment_only(
    service,
    db_session,
    model,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    create_assignment(
        db_session,
        student,
        model,
        0,
        created_at=now - timedelta(days=1),
    )

    create_assignment(
        db_session,
        student,
        model,
        2,
        created_at=now,
    )

    distribution = service.get_distribution()

    assert distribution.total_students == 1

    assert {cluster.cluster_id: cluster.student_count for cluster in distribution.clusters} == {
        0: 0,
        1: 0,
        2: 1,
    }


def test_distribution_model_version_isolation(
    service,
    provider,
    db_session,
    model,
):
    previous_model = MLModelRepository(
        db_session,
    ).get_or_register(
        ProviderMetadata(
            name=provider.metadata.name,
            model_type="clustering",
            version="0.0.1",
            is_mock=True,
        ),
    )

    student = create_student(db_session)

    create_assignment(
        db_session,
        student,
        previous_model,
        0,
    )

    create_assignment(
        db_session,
        student,
        model,
        1,
    )

    distribution = service.get_distribution()

    assert distribution.model.id == model.id
    assert distribution.total_students == 1

    assert {cluster.cluster_id: cluster.student_count for cluster in distribution.clusters} == {
        0: 0,
        1: 1,
        2: 0,
    }


def test_unknown_cluster(service, model):
    with pytest.raises(NotFoundError) as exc:
        service.list_students(
            999,
            PaginationParams(),
        )

    assert exc.value.code == "CLUSTER_NOT_FOUND"


def test_empty_cluster_membership(service, model):
    response = service.list_students(
        0,
        PaginationParams(),
    )

    assert response.items == []
    assert response.pagination.total_items == 0
    assert response.pagination.total_pages == 0


def test_cluster_membership(
    service,
    db_session,
    model,
):
    first = create_student(db_session)
    second = create_student(db_session)
    third = create_student(db_session)

    create_assignment(db_session, first, model, 0)
    create_assignment(db_session, second, model, 0)
    create_assignment(db_session, third, model, 1)

    response = service.list_students(
        0,
        PaginationParams(),
    )

    assert {student.id for student in response.items} == {
        first.id,
        second.id,
    }

    assert response.pagination.total_items == 2


def test_cluster_membership_pagination(
    service,
    db_session,
    model,
):
    for _ in range(5):
        student = create_student(db_session)

        create_assignment(
            db_session,
            student,
            model,
            0,
        )

    first = service.list_students(
        0,
        PaginationParams(page=1, page_size=2),
    )

    second = service.list_students(
        0,
        PaginationParams(page=2, page_size=2),
    )

    third = service.list_students(
        0,
        PaginationParams(page=3, page_size=2),
    )

    assert len(first.items) == 2
    assert len(second.items) == 2
    assert len(third.items) == 1

    assert first.pagination.total_items == 5
    assert first.pagination.total_pages == 3

    assert len({student.id for student in (first.items + second.items + third.items)}) == 5


def test_membership_page_out_of_range(
    service,
    db_session,
    model,
):
    student = create_student(db_session)

    create_assignment(db_session, student, model, 0)

    response = service.list_students(
        0,
        PaginationParams(page=5, page_size=2),
    )

    assert response.items == []
    assert response.pagination.total_items == 1
    assert response.pagination.total_pages == 1


def test_duplicate_cluster_definitions(
    service,
    provider,
    model,
    monkeypatch,
):
    cluster = provider.get_clusters()[0]

    monkeypatch.setattr(
        provider,
        "get_clusters",
        lambda: [cluster, cluster],
    )

    with pytest.raises(ServiceUnavailableError) as exc:
        service.get_distribution()

    assert exc.value.code == "INVALID_CLUSTER_DEFINITIONS"


def test_missing_cluster_definitions(
    service,
    provider,
    model,
    monkeypatch,
):
    monkeypatch.setattr(
        provider,
        "get_clusters",
        lambda: [],
    )

    with pytest.raises(ServiceUnavailableError) as exc:
        service.get_distribution()

    assert exc.value.code == "INVALID_CLUSTER_DEFINITIONS"


def test_distribution_generated_at(service, model):
    before = datetime.now(UTC)

    response = service.get_distribution()

    after = datetime.now(UTC)

    assert response.generated_at.tzinfo is not None
    assert before <= response.generated_at <= after


def test_distribution_schema_compatibility(
    service,
    model,
):
    response = service.get_distribution()

    restored = ClusterDistributionResponse.model_validate_json(
        response.model_dump_json(),
    )

    assert restored == response


def test_membership_schema_compatibility(
    service,
    db_session,
    model,
):
    student = create_student(db_session)

    create_assignment(db_session, student, model, 0)

    response = service.list_students(
        0,
        PaginationParams(),
    )

    restored = StudentListResponse.model_validate_json(
        response.model_dump_json(),
    )

    assert restored == response


def test_queries_do_not_execute_inference(
    service,
    provider,
    model,
    monkeypatch,
):
    def unexpected_inference(features):
        pytest.fail(
            "Clustering queries must not execute inference",
        )

    monkeypatch.setattr(
        provider,
        "predict",
        unexpected_inference,
    )

    service.get_distribution()

    service.list_students(
        0,
        PaginationParams(),
    )


def test_queries_do_not_create_predictions(
    service,
    db_session,
    model,
):
    student = create_student(db_session)

    create_assignment(db_session, student, model, 0)

    repository = PredictionRepository(db_session)

    initial_count = repository.count_by_student(
        student.id,
    )

    for _ in range(3):
        service.get_distribution()

        service.list_students(
            0,
            PaginationParams(),
        )

    assert (
        repository.count_by_student(
            student.id,
        )
        == initial_count
    )


def test_distribution_matches_membership(
    service,
    db_session,
    model,
):
    for cluster_id in (0, 0, 1, 2, 2):
        student = create_student(db_session)

        create_assignment(
            db_session,
            student,
            model,
            cluster_id,
        )

    distribution = service.get_distribution()

    for cluster in distribution.clusters:
        membership = service.list_students(
            cluster.cluster_id,
            PaginationParams(),
        )

        assert membership.pagination.total_items == cluster.student_count

    assert distribution.total_students == 5
