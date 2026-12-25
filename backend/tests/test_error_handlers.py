import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.error_handlers import register_error_handlers
from app.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
)
from app.main import app
from app.schemas.common import ErrorResponse


@pytest.fixture
def client() -> TestClient:
    test_app = FastAPI()
    register_error_handlers(test_app)

    @test_app.get("/validation")
    def validation_endpoint(quantity: int) -> dict:
        return {"quantity": quantity}

    @test_app.get("/unexpected")
    def unexpected_endpoint() -> None:
        raise RuntimeError("Sensitive internal error")

    return TestClient(
        test_app,
        raise_server_exceptions=False,
    )


@pytest.mark.parametrize(
    ("error_class", "expected_status"),
    [
        (BadRequestError, 400),
        (NotFoundError, 404),
        (ConflictError, 409),
        (ServiceUnavailableError, 503),
        (AppError, 500),
    ],
)
def test_application_error(
    error_class: type[AppError],
    expected_status: int,
) -> None:
    test_app = FastAPI()
    register_error_handlers(test_app)

    @test_app.get("/error")
    def error_endpoint() -> None:
        raise error_class("TEST_ERROR", "Test error message")

    client = TestClient(test_app)
    response = client.get("/error")

    assert response.status_code == expected_status

    error = ErrorResponse.model_validate(response.json())

    assert error.code == "TEST_ERROR"
    assert error.message == "Test error message"
    assert error.details == []


def test_validation_error(client: TestClient) -> None:
    response = client.get("/validation?quantity=invalid")

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())

    assert error.code == "VALIDATION_ERROR"
    assert len(error.details) == 1
    assert error.details[0].field == "query.quantity"


def test_missing_route(client: TestClient) -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404

    error = ErrorResponse.model_validate(response.json())

    assert error.code == "HTTP_404"


def test_method_not_allowed(client: TestClient) -> None:
    response = client.post("/validation")

    assert response.status_code == 405
    assert "GET" in response.headers["allow"]

    error = ErrorResponse.model_validate(response.json())

    assert error.code == "HTTP_405"


def test_unexpected_error(client: TestClient) -> None:
    response = client.get("/unexpected")

    assert response.status_code == 500

    error = ErrorResponse.model_validate(response.json())

    assert error.code == "INTERNAL_SERVER_ERROR"
    assert "Sensitive internal error" not in response.text


def test_main_application_error_registration() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404

    error = ErrorResponse.model_validate(response.json())

    assert error.code == "HTTP_404"
