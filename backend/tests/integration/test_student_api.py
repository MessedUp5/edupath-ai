from collections.abc import Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import create_app
from app.schemas.common import ErrorResponse
from app.schemas.student import (
    StudentListResponse,
    StudentResponse,
)

BASE_URL = "/api/v1/students"


@pytest.fixture
def client(
    db_session: Session,
) -> Generator[TestClient, None, None]:
    application = create_app()

    def override_get_db():
        yield db_session

    application.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(application) as test_client:
            yield test_client
    finally:
        application.dependency_overrides.clear()


def create_student(
    client: TestClient,
    **kwargs,
) -> StudentResponse:
    payload = {
        "student_code": f"STU-{uuid4().hex}",
        **kwargs,
    }

    response = client.post(BASE_URL, json=payload)

    assert response.status_code == 201

    return StudentResponse.model_validate(response.json())


def test_api_create_student(client: TestClient) -> None:
    student = create_student(
        client,
        first_name="Demo",
        programme="Computer Science",
    )

    assert student.first_name == "Demo"
    assert student.programme == "Computer Science"
    assert student.is_active is True


def test_api_duplicate_student_code(
    client: TestClient,
) -> None:
    student = create_student(client)

    response = client.post(
        BASE_URL,
        json={"student_code": student.student_code},
    )

    assert response.status_code == 409

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "STUDENT_CODE_EXISTS"


def test_api_get_student(client: TestClient) -> None:
    student = create_student(client)

    response = client.get(f"{BASE_URL}/{student.id}")

    assert response.status_code == 200

    result = StudentResponse.model_validate(response.json())
    assert result.id == student.id


def test_api_get_missing_student(
    client: TestClient,
) -> None:
    response = client.get(f"{BASE_URL}/{uuid4()}")

    assert response.status_code == 404

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "STUDENT_NOT_FOUND"


def test_api_invalid_student_id(
    client: TestClient,
) -> None:
    response = client.get(f"{BASE_URL}/invalid-uuid")

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "VALIDATION_ERROR"


def test_api_empty_student_list(
    client: TestClient,
) -> None:
    response = client.get(BASE_URL)

    assert response.status_code == 200

    result = StudentListResponse.model_validate(response.json())

    assert result.items == []
    assert result.pagination.total_items == 0


def test_api_list_students(client: TestClient) -> None:
    first = create_student(client)
    second = create_student(client)

    response = client.get(BASE_URL)

    assert response.status_code == 200

    result = StudentListResponse.model_validate(response.json())
    student_ids = {student.id for student in result.items}

    assert first.id in student_ids
    assert second.id in student_ids
    assert result.pagination.total_items == 2


def test_api_student_pagination(
    client: TestClient,
) -> None:
    for _ in range(5):
        create_student(client)

    response = client.get(
        BASE_URL,
        params={"page": 2, "page_size": 2},
    )

    assert response.status_code == 200

    result = StudentListResponse.model_validate(response.json())

    assert len(result.items) == 2
    assert result.pagination.page == 2
    assert result.pagination.page_size == 2
    assert result.pagination.total_items == 5
    assert result.pagination.total_pages == 3


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
        {"is_active": "invalid"},
    ],
)
def test_api_invalid_pagination(
    client: TestClient,
    params: dict,
) -> None:
    response = client.get(BASE_URL, params=params)

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"student_code": ""},
        {"student_code": "DEMO", "email": "invalid"},
        {"student_code": "DEMO", "unknown_field": True},
    ],
)
def test_api_invalid_student_creation(
    client: TestClient,
    payload: dict,
) -> None:
    response = client.post(BASE_URL, json=payload)

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "VALIDATION_ERROR"


def test_api_update_student(client: TestClient) -> None:
    student = create_student(
        client,
        first_name="Demo",
        programme="Computer Science",
    )

    response = client.patch(
        f"{BASE_URL}/{student.id}",
        json={"programme": "Software Engineering"},
    )

    assert response.status_code == 200

    updated = StudentResponse.model_validate(response.json())

    assert updated.programme == "Software Engineering"
    assert updated.first_name == "Demo"


def test_api_update_duplicate_code(
    client: TestClient,
) -> None:
    first = create_student(client)
    second = create_student(client)

    response = client.patch(
        f"{BASE_URL}/{second.id}",
        json={"student_code": first.student_code},
    )

    assert response.status_code == 409

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "STUDENT_CODE_EXISTS"


def test_api_update_missing_student(
    client: TestClient,
) -> None:
    response = client.patch(
        f"{BASE_URL}/{uuid4()}",
        json={"programme": "Computer Science"},
    )

    assert response.status_code == 404


def test_api_empty_update(client: TestClient) -> None:
    student = create_student(client)

    response = client.patch(
        f"{BASE_URL}/{student.id}",
        json={},
    )

    assert response.status_code == 422


def test_api_deactivate_student(
    client: TestClient,
) -> None:
    student = create_student(client)

    response = client.delete(f"{BASE_URL}/{student.id}")

    assert response.status_code == 204
    assert response.content == b""

    result = client.get(f"{BASE_URL}/{student.id}")

    assert result.status_code == 200
    assert result.json()["is_active"] is False


def test_api_deactivate_missing_student(
    client: TestClient,
) -> None:
    response = client.delete(f"{BASE_URL}/{uuid4()}")

    assert response.status_code == 404


def test_api_filter_students(client: TestClient) -> None:
    active = create_student(client)
    inactive = create_student(client)

    response = client.delete(f"{BASE_URL}/{inactive.id}")
    assert response.status_code == 204

    active_response = client.get(
        BASE_URL,
        params={"is_active": True},
    )

    inactive_response = client.get(
        BASE_URL,
        params={"is_active": False},
    )

    assert active_response.status_code == 200
    assert inactive_response.status_code == 200

    active_result = StudentListResponse.model_validate(
        active_response.json(),
    )

    inactive_result = StudentListResponse.model_validate(
        inactive_response.json(),
    )

    assert active_result.pagination.total_items == 1
    assert inactive_result.pagination.total_items == 1
    assert active_result.items[0].id == active.id
    assert inactive_result.items[0].id == inactive.id


def test_api_reactivate_student(
    client: TestClient,
) -> None:
    student = create_student(client)

    response = client.delete(f"{BASE_URL}/{student.id}")
    assert response.status_code == 204

    response = client.patch(
        f"{BASE_URL}/{student.id}",
        json={"is_active": True},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is True


def test_api_student_openapi_contract(
    client: TestClient,
) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    assert "get" in paths[BASE_URL]
    assert "post" in paths[BASE_URL]

    student_path = paths[f"{BASE_URL}/{{student_id}}"]

    assert "get" in student_path
    assert "patch" in student_path
    assert "delete" in student_path

    validation_schema = paths[BASE_URL]["post"]["responses"]["422"]["content"]["application/json"][
        "schema"
    ]

    assert validation_schema["$ref"].endswith(
        "/ErrorResponse",
    )
