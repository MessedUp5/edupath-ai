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
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository
from app.schemas.dashboard import DashboardSummaryResponse
from app.schemas.prediction import PredictionRequest
from app.services.prediction import PredictionService

BASE_URL = "/api/v1/dashboard/summary"

FEATURES = {
    "curricular_units_enrolled": 6,
    "curricular_units_approved": 4,
    "curricular_units_grade": 12.5,
}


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


def create_student(client):
    response = client.post(
        "/api/v1/students",
        json={
            "student_code": f"TEST-{uuid4().hex}",
            "first_name": "Demo",
            "last_name": "Student",
        },
    )

    assert response.status_code == 201

    return response.json()


def create_prediction(client, student, endpoint):
    response = client.post(
        f"/api/v1/predictions/{endpoint}",
        json={
            "student_id": student["id"],
            "features": FEATURES,
        },
    )

    assert response.status_code == 201

    return response.json()


def test_empty_dashboard(client):
    response = client.get(BASE_URL)

    assert response.status_code == 200

    summary = DashboardSummaryResponse.model_validate(
        response.json(),
    )

    assert summary.students.total_students == 0
    assert summary.predictions.total_predictions == 0
    assert summary.recent_predictions == []
    assert summary.includes_mock_predictions is False


def test_dashboard_student_statistics(client):
    create_student(client)
    inactive = create_student(client)

    response = client.delete(
        f"/api/v1/students/{inactive['id']}",
    )

    assert response.status_code == 204

    response = client.get(BASE_URL)

    assert response.status_code == 200

    assert response.json()["students"] == {
        "total_students": 2,
        "active_students": 1,
        "inactive_students": 1,
    }


def test_dashboard_prediction_statistics(
    client,
    providers,
    db_session,
):
    student = create_student(client)

    create_prediction(client, student, "academic")
    create_prediction(client, student, "academic")
    create_prediction(client, student, "dropout")

    service = PredictionService(
        session=db_session,
        providers=providers,
    )

    service.predict_clustering(
        PredictionRequest.model_validate(
            {
                "student_id": student["id"],
                "features": FEATURES,
            }
        ),
    )

    response = client.get(BASE_URL)

    assert response.status_code == 200

    assert response.json()["predictions"] == {
        "total_predictions": 4,
        "academic_predictions": 2,
        "dropout_predictions": 1,
        "clustering_predictions": 1,
    }


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_dashboard_risk_distribution(
    client,
    endpoint,
):
    assessed = create_student(client)
    create_student(client)

    prediction = create_prediction(
        client,
        assessed,
        endpoint,
    )

    risk_level = prediction["result"]["risk_level"]

    response = client.get(BASE_URL)

    assert response.status_code == 200

    distribution = response.json()[f"{endpoint}_risk"]

    assert distribution[risk_level] == 1
    assert distribution["unassessed"] == 1
    assert sum(distribution.values()) == 2


def test_dashboard_counts_latest_prediction_only(client):
    student = create_student(client)

    create_prediction(client, student, "academic")
    create_prediction(client, student, "academic")
    create_prediction(client, student, "academic")

    response = client.get(BASE_URL)

    assert response.status_code == 200

    data = response.json()

    assert data["predictions"]["total_predictions"] == 3
    assert sum(data["academic_risk"].values()) == 1
    assert data["academic_risk"]["unassessed"] == 0


def test_dashboard_excludes_inactive_student_risk(client):
    student = create_student(client)

    create_prediction(client, student, "dropout")

    response = client.delete(
        f"/api/v1/students/{student['id']}",
    )

    assert response.status_code == 204

    response = client.get(BASE_URL)

    assert response.status_code == 200

    data = response.json()

    assert data["students"]["active_students"] == 0
    assert data["predictions"]["dropout_predictions"] == 1
    assert sum(data["dropout_risk"].values()) == 0


def test_dashboard_recent_predictions(client):
    student = create_student(client)

    prediction = create_prediction(
        client,
        student,
        "academic",
    )

    response = client.get(BASE_URL)

    assert response.status_code == 200

    recent = response.json()["recent_predictions"]

    assert len(recent) == 1
    assert recent[0]["id"] == prediction["id"]
    assert recent[0]["result"] == prediction["result"]
    assert recent[0]["model"]["is_mock"] is True
    assert recent[0]["explanation_available"] is True


def test_dashboard_recent_prediction_limit(client):
    student = create_student(client)

    for _ in range(12):
        create_prediction(client, student, "academic")

    response = client.get(BASE_URL)

    assert response.status_code == 200

    data = response.json()

    assert data["predictions"]["total_predictions"] == 12
    assert len(data["recent_predictions"]) == 10


def test_dashboard_mock_indicator(client):
    student = create_student(client)

    create_prediction(client, student, "academic")

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json()["includes_mock_predictions"] is True


@pytest.mark.parametrize(
    ("environment", "ml_provider"),
    [
        ("testing", "real"),
        ("production", "mock"),
    ],
)
def test_dashboard_available_without_ml_provider(
    client,
    application,
    environment,
    ml_provider,
):
    student = create_student(client)

    create_prediction(client, student, "academic")

    def unavailable_registry():
        return create_provider_registry(
            Settings(
                environment=environment,
                ml_provider=ml_provider,
            ),
        )

    application.dependency_overrides[get_provider_registry] = unavailable_registry

    response = client.post(
        "/api/v1/predictions/academic",
        json={
            "student_id": student["id"],
            "features": FEATURES,
        },
    )

    assert response.status_code == 503

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json()["predictions"]["total_predictions"] == 1


def test_dashboard_does_not_execute_inference(
    client,
    providers,
    monkeypatch,
):
    student = create_student(client)

    create_prediction(client, student, "academic")

    def unexpected_inference(features):
        pytest.fail(
            "Dashboard must not execute inference",
        )

    for provider in (
        providers.academic,
        providers.dropout,
        providers.clustering,
    ):
        monkeypatch.setattr(
            provider,
            "predict",
            unexpected_inference,
        )

    response = client.get(BASE_URL)

    assert response.status_code == 200


def test_dashboard_does_not_modify_database(
    client,
    db_session,
):
    from uuid import UUID

    student = create_student(client)

    create_prediction(client, student, "academic")

    predictions = PredictionRepository(db_session)
    models = MLModelRepository(db_session)

    student_id = UUID(student["id"])

    initial_predictions = predictions.count_by_student(
        student_id,
    )

    initial_models = len(models.list_models())

    for _ in range(3):
        response = client.get(BASE_URL)
        assert response.status_code == 200

    assert (
        predictions.count_by_student(
            student_id,
        )
        == initial_predictions
    )

    assert len(models.list_models()) == initial_models


def test_dashboard_openapi_contract(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

    operation = response.json()["paths"][BASE_URL]["get"]

    assert "Dashboard" in operation["tags"]
    assert "200" in operation["responses"]
    assert "500" in operation["responses"]

    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]

    assert schema["$ref"].endswith(
        "/DashboardSummaryResponse",
    )


def test_dashboard_safe_internal_error(
    application,
    monkeypatch,
):
    from app.services.dashboard import DashboardService

    def failing_summary(self):
        raise RuntimeError("Sensitive internal error details")

    monkeypatch.setattr(
        DashboardService,
        "get_summary",
        failing_summary,
    )

    with TestClient(
        application,
        raise_server_exceptions=False,
    ) as client:
        response = client.get(BASE_URL)

    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_SERVER_ERROR"
    assert "Sensitive internal error details" not in response.text
