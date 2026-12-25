from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app

client = TestClient(app)


def test_health_check():
    settings = get_settings()

    response = client.get(f"{settings.api_v1_prefix}/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }


def test_openapi_schema():
    settings = get_settings()

    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert f"{settings.api_v1_prefix}/health" in response.json()["paths"]


def test_unknown_endpoint():
    response = client.get("/nonexistent")

    assert response.status_code == 404
