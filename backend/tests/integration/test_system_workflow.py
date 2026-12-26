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
from app.schemas.prediction import PredictionRequest
from app.services.prediction import PredictionService

BASE_URL = "/api/v1"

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
def client(db_session, providers):
    application = create_app()

    def override_get_db():
        yield db_session

    application.dependency_overrides[get_db] = override_get_db

    application.dependency_overrides[get_provider_registry] = lambda: providers

    with TestClient(application) as client:
        yield client

    application.dependency_overrides.clear()


def create_student(client):
    response = client.post(
        f"{BASE_URL}/students",
        json={
            "student_code": f"TEST-{uuid4().hex}",
            "first_name": "Demo",
            "last_name": "Student",
            "programme": "Computer Science",
        },
    )

    assert response.status_code == 201

    return response.json()


def create_prediction(client, student_id, model_type):
    response = client.post(
        f"{BASE_URL}/predictions/{model_type}",
        json={
            "student_id": student_id,
            "features": FEATURES,
        },
    )

    assert response.status_code == 201

    return response.json()


def test_complete_student_lifecycle(
    client,
    db_session,
    providers,
):
    student = create_student(client)
    student_id = student["id"]

    response = client.post(
        f"{BASE_URL}/students/{student_id}/academic-records",
        json={
            "academic_year": 1,
            "semester": 1,
            "metrics": FEATURES,
        },
    )

    assert response.status_code == 201

    response = client.get(
        f"{BASE_URL}/students/{student_id}/academic-records",
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["metrics"] == FEATURES

    academic = create_prediction(
        client,
        student_id,
        "academic",
    )

    dropout = create_prediction(
        client,
        student_id,
        "dropout",
    )

    for prediction in (academic, dropout):
        assert prediction["model"]["is_mock"] is True

        prediction_id = prediction["id"]

        response = client.get(
            f"{BASE_URL}/predictions/{prediction_id}",
        )

        assert response.status_code == 200
        assert response.json()["id"] == prediction_id

        response = client.get(
            f"{BASE_URL}/predictions/{prediction_id}/explanation",
        )

        assert response.status_code == 200
        assert response.json()["is_mock"] is True
        assert response.json()["explanation"]["method"] == "mock"

    service = PredictionService(
        session=db_session,
        providers=providers,
    )

    clustering = service.predict_clustering(
        PredictionRequest.model_validate(
            {
                "student_id": student_id,
                "features": FEATURES,
            }
        ),
    )

    cluster_id = clustering.result["cluster_id"]

    response = client.get(
        f"{BASE_URL}/students/{student_id}/predictions",
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 3

    response = client.get(
        f"{BASE_URL}/dashboard/summary",
    )

    assert response.status_code == 200

    dashboard = response.json()

    assert dashboard["students"]["active_students"] == 1
    assert dashboard["predictions"]["total_predictions"] == 3
    assert dashboard["includes_mock_predictions"] is True

    academic_risk = academic["result"]["risk_level"]
    dropout_risk = dropout["result"]["risk_level"]

    assert dashboard["academic_risk"][academic_risk] == 1
    assert dashboard["dropout_risk"][dropout_risk] == 1

    response = client.get(f"{BASE_URL}/clusters")

    assert response.status_code == 200
    assert response.json()["total_students"] == 1

    response = client.get(
        f"{BASE_URL}/clusters/{cluster_id}/students",
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 1
    assert response.json()["items"][0]["id"] == student_id

    response = client.delete(
        f"{BASE_URL}/students/{student_id}",
    )

    assert response.status_code == 204

    response = client.get(
        f"{BASE_URL}/dashboard/summary",
    )

    assert response.status_code == 200

    dashboard = response.json()

    assert dashboard["students"]["active_students"] == 0
    assert dashboard["students"]["inactive_students"] == 1
    assert dashboard["predictions"]["total_predictions"] == 3
    assert sum(dashboard["academic_risk"].values()) == 0
    assert sum(dashboard["dropout_risk"].values()) == 0

    response = client.get(f"{BASE_URL}/clusters")

    assert response.status_code == 200
    assert response.json()["total_students"] == 0

    response = client.get(
        f"{BASE_URL}/clusters/{cluster_id}/students",
    )

    assert response.status_code == 200
    assert response.json()["items"] == []

    response = client.get(
        f"{BASE_URL}/students/{student_id}/predictions",
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 3

    response = client.post(
        f"{BASE_URL}/predictions/academic",
        json={
            "student_id": student_id,
            "features": FEATURES,
        },
    )

    assert response.status_code == 400
    assert response.json()["code"] == "STUDENT_INACTIVE"


def test_reactivation_restores_dashboard_membership(
    client,
    db_session,
    providers,
):
    student = create_student(client)
    student_id = student["id"]

    create_prediction(
        client,
        student_id,
        "academic",
    )

    service = PredictionService(
        session=db_session,
        providers=providers,
    )

    assignment = service.predict_clustering(
        PredictionRequest.model_validate(
            {
                "student_id": student_id,
                "features": FEATURES,
            }
        ),
    )

    cluster_id = assignment.result["cluster_id"]

    response = client.delete(
        f"{BASE_URL}/students/{student_id}",
    )

    assert response.status_code == 204

    response = client.patch(
        f"{BASE_URL}/students/{student_id}",
        json={"is_active": True},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is True

    response = client.get(
        f"{BASE_URL}/dashboard/summary",
    )

    assert response.status_code == 200

    dashboard = response.json()

    assert dashboard["students"]["active_students"] == 1
    assert dashboard["predictions"]["total_predictions"] == 2
    assert dashboard["academic_risk"]["unassessed"] == 0

    response = client.get(
        f"{BASE_URL}/clusters/{cluster_id}/students",
    )

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 1
    assert response.json()["items"][0]["id"] == student_id
