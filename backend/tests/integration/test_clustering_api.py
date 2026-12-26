from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.session import get_db
from app.main import create_app
from app.ml.registry import (
    create_provider_registry,
    get_provider_registry,
)
from app.models.student import Student
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository
from app.schemas.clustering import ClusterDistributionResponse
from app.schemas.student import StudentListResponse

BASE_URL = "/api/v1/clusters"


@pytest.fixture
def providers():
    return create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )


@pytest.fixture
def application(db_session, providers):
    application = create_app()

    def override_get_db():
        yield db_session

    application.dependency_overrides[get_db] = override_get_db

    application.dependency_overrides[get_provider_registry] = lambda: providers

    yield application

    application.dependency_overrides.clear()


@pytest.fixture
def client(application):
    with TestClient(application) as client:
        yield client


@pytest.fixture
def model(db_session, providers):
    return MLModelRepository(db_session).get_or_register(
        providers.clustering.metadata,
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
):
    return PredictionRepository(session).create(
        student_id=student.id,
        model_id=model.id,
        input_features={"grade": 12.5},
        result={
            "cluster_id": cluster_id,
            "label": f"Cluster {cluster_id}",
            "characteristics": {},
        },
    )


def test_unregistered_clustering_model(client):
    response = client.get(BASE_URL)

    assert response.status_code == 503
    assert response.json()["code"] == ("CLUSTERING_MODEL_NOT_REGISTERED")


def test_unregistered_model_membership(client):
    response = client.get(
        f"{BASE_URL}/0/students",
    )

    assert response.status_code == 503
    assert response.json()["code"] == ("CLUSTERING_MODEL_NOT_REGISTERED")


def test_empty_cluster_distribution(client, model):
    response = client.get(BASE_URL)

    assert response.status_code == 200

    distribution = ClusterDistributionResponse.model_validate(
        response.json(),
    )

    assert distribution.total_students == 0
    assert distribution.model.is_mock is True
    assert len(distribution.clusters) == 3

    assert all(cluster.student_count == 0 for cluster in distribution.clusters)


def test_cluster_distribution_counts(
    client,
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

    response = client.get(BASE_URL)

    assert response.status_code == 200

    data = response.json()

    assert data["total_students"] == 5

    assert {cluster["cluster_id"]: cluster["student_count"] for cluster in data["clusters"]} == {
        0: 2,
        1: 1,
        2: 2,
    }


def test_cluster_model_metadata(
    client,
    model,
    providers,
):
    response = client.get(BASE_URL)

    assert response.status_code == 200

    metadata = response.json()["model"]

    assert metadata["id"] == str(model.id)
    assert metadata["name"] == providers.clustering.metadata.name
    assert metadata["version"] == providers.clustering.metadata.version
    assert metadata["model_type"] == "clustering"
    assert metadata["is_mock"] is True


def test_cluster_membership(
    client,
    db_session,
    model,
):
    first = create_student(db_session)
    second = create_student(db_session)
    third = create_student(db_session)

    create_assignment(db_session, first, model, 0)
    create_assignment(db_session, second, model, 0)
    create_assignment(db_session, third, model, 1)

    response = client.get(
        f"{BASE_URL}/0/students",
    )

    assert response.status_code == 200

    membership = StudentListResponse.model_validate(
        response.json(),
    )

    assert {student.id for student in membership.items} == {
        first.id,
        second.id,
    }

    assert membership.pagination.total_items == 2


def test_empty_cluster_membership(client, model):
    response = client.get(
        f"{BASE_URL}/0/students",
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["pagination"]["total_items"] == 0
    assert data["pagination"]["total_pages"] == 0


def test_unknown_cluster(client, model):
    response = client.get(
        f"{BASE_URL}/999/students",
    )

    assert response.status_code == 404
    assert response.json()["code"] == "CLUSTER_NOT_FOUND"


@pytest.mark.parametrize(
    "cluster_id",
    ["-1", "invalid", "1.5"],
)
def test_invalid_cluster_id(
    client,
    model,
    cluster_id,
):
    response = client.get(
        f"{BASE_URL}/{cluster_id}/students",
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_cluster_membership_pagination(
    client,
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

    all_ids = set()

    for page, expected_size in ((1, 2), (2, 2), (3, 1)):
        response = client.get(
            f"{BASE_URL}/0/students",
            params={
                "page": page,
                "page_size": 2,
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert len(data["items"]) == expected_size
        assert data["pagination"]["page"] == page
        assert data["pagination"]["total_items"] == 5
        assert data["pagination"]["total_pages"] == 3

        all_ids.update(student["id"] for student in data["items"])

    assert len(all_ids) == 5


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"page_size": 0},
        {"page_size": 101},
        {"page": "invalid"},
    ],
)
def test_invalid_pagination(
    client,
    model,
    params,
):
    response = client.get(
        f"{BASE_URL}/0/students",
        params=params,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_inactive_students_excluded(
    client,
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

    distribution = client.get(BASE_URL)

    assert distribution.status_code == 200
    assert distribution.json()["total_students"] == 1

    membership = client.get(
        f"{BASE_URL}/0/students",
    )

    assert membership.status_code == 200

    assert [student["id"] for student in membership.json()["items"]] == [
        str(active.id),
    ]


def test_inactive_model(
    client,
    db_session,
    model,
):
    model.is_active = False
    db_session.flush()

    for url in (
        BASE_URL,
        f"{BASE_URL}/0/students",
    ):
        response = client.get(url)

        assert response.status_code == 503
        assert response.json()["code"] == "ML_MODEL_INACTIVE"


@pytest.mark.parametrize(
    ("environment", "ml_provider", "error_code"),
    [
        (
            "testing",
            "real",
            "ML_PROVIDER_UNAVAILABLE",
        ),
        (
            "production",
            "mock",
            "MOCK_PROVIDER_DISABLED",
        ),
    ],
)
def test_provider_unavailable(
    client,
    application,
    environment,
    ml_provider,
    error_code,
):
    def unavailable_registry():
        return create_provider_registry(
            Settings(
                environment=environment,
                ml_provider=ml_provider,
            ),
        )

    application.dependency_overrides[get_provider_registry] = unavailable_registry

    for url in (
        BASE_URL,
        f"{BASE_URL}/0/students",
    ):
        response = client.get(url)

        assert response.status_code == 503
        assert response.json()["code"] == error_code


def test_queries_do_not_execute_inference(
    client,
    providers,
    model,
    monkeypatch,
):
    def unexpected_inference(features):
        pytest.fail(
            "Clustering GET requests must not execute inference",
        )

    monkeypatch.setattr(
        providers.clustering,
        "predict",
        unexpected_inference,
    )

    assert client.get(BASE_URL).status_code == 200

    assert (
        client.get(
            f"{BASE_URL}/0/students",
        ).status_code
        == 200
    )


def test_queries_do_not_modify_database(
    client,
    db_session,
    model,
):
    student = create_student(db_session)

    create_assignment(db_session, student, model, 0)

    predictions = PredictionRepository(db_session)
    models = MLModelRepository(db_session)

    initial_predictions = predictions.count_by_student(
        student.id,
    )

    initial_models = len(models.list_models())

    for _ in range(3):
        assert client.get(BASE_URL).status_code == 200

        assert (
            client.get(
                f"{BASE_URL}/0/students",
            ).status_code
            == 200
        )

    assert (
        predictions.count_by_student(
            student.id,
        )
        == initial_predictions
    )

    assert len(models.list_models()) == initial_models


def test_distribution_matches_membership(
    client,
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

    response = client.get(BASE_URL)

    assert response.status_code == 200

    for cluster in response.json()["clusters"]:
        cluster_id = cluster["cluster_id"]

        membership = client.get(
            f"{BASE_URL}/{cluster_id}/students",
        )

        assert membership.status_code == 200

        assert membership.json()["pagination"]["total_items"] == cluster["student_count"]


def test_clustering_openapi_contract(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    distribution = paths[BASE_URL]["get"]

    membership = paths[BASE_URL + "/{cluster_id}/students"]["get"]

    assert "Clustering" in distribution["tags"]
    assert "Clustering" in membership["tags"]

    assert {"200", "500", "503"}.issubset(
        distribution["responses"],
    )

    assert {"200", "404", "422", "500", "503"}.issubset(
        membership["responses"],
    )

    distribution_schema = distribution["responses"]["200"]["content"]["application/json"]["schema"]

    membership_schema = membership["responses"]["200"]["content"]["application/json"]["schema"]

    assert distribution_schema["$ref"].endswith(
        "/ClusterDistributionResponse",
    )

    assert membership_schema["$ref"].endswith(
        "/StudentListResponse",
    )


def test_safe_internal_error(
    application,
    monkeypatch,
):
    from app.services.clustering import ClusteringService

    def failing_distribution(self):
        raise RuntimeError("Sensitive internal error details")

    monkeypatch.setattr(
        ClusteringService,
        "get_distribution",
        failing_distribution,
    )

    with TestClient(
        application,
        raise_server_exceptions=False,
    ) as client:
        response = client.get(BASE_URL)

    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_SERVER_ERROR"
    assert "Sensitive internal error details" not in response.text
