from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.main import app

client = TestClient(app)
settings = get_settings()


def test_readiness_database_connected() -> None:
    with patch("app.api.v1.readiness.engine.connect") as mock_connect:
        response = client.get(f"{settings.api_v1_prefix}/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected",
    }

    connection = mock_connect.return_value.__enter__.return_value
    connection.execute.assert_called_once()


def test_readiness_database_unavailable() -> None:
    with patch(
        "app.api.v1.readiness.engine.connect",
        side_effect=OperationalError(
            statement=None,
            params=None,
            orig=Exception("Database unavailable"),
        ),
    ):
        response = client.get(f"{settings.api_v1_prefix}/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": "unavailable",
    }


def test_liveness_independent_of_database() -> None:
    with patch(
        "app.api.v1.readiness.engine.connect",
        side_effect=OperationalError(
            statement=None,
            params=None,
            orig=Exception("Database unavailable"),
        ),
    ) as mock_connect:
        response = client.get(f"{settings.api_v1_prefix}/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    mock_connect.assert_not_called()
