from collections.abc import Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import create_app
from app.schemas.academic_record import AcademicRecordResponse
from app.schemas.common import ErrorResponse

BASE_URL = "/api/v1"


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


def create_student(client: TestClient) -> str:
    response = client.post(
        f"{BASE_URL}/students",
        json={"student_code": f"STU-{uuid4().hex}"},
    )

    assert response.status_code == 201

    return response.json()["id"]


def records_url(student_id: str) -> str:
    return f"{BASE_URL}/students/{student_id}/academic-records"


def create_record(
    client: TestClient,
    student_id: str,
    academic_year: int = 1,
    semester: int = 1,
    metrics: dict | None = None,
) -> AcademicRecordResponse:
    response = client.post(
        records_url(student_id),
        json={
            "academic_year": academic_year,
            "semester": semester,
            "metrics": metrics if metrics is not None else {},
        },
    )

    assert response.status_code == 201

    return AcademicRecordResponse.model_validate(
        response.json(),
    )


def test_api_create_academic_record(
    client: TestClient,
) -> None:
    student_id = create_student(client)

    record = create_record(
        client,
        student_id,
        metrics={
            "curricular_units_enrolled": 6,
            "curricular_units_approved": 5,
        },
    )

    assert str(record.student_id) == student_id
    assert record.academic_year == 1
    assert record.semester == 1
    assert record.metrics["curricular_units_approved"] == 5


def test_api_create_record_missing_student(
    client: TestClient,
) -> None:
    response = client.post(
        records_url(str(uuid4())),
        json={"academic_year": 1, "semester": 1},
    )

    assert response.status_code == 404

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "STUDENT_NOT_FOUND"


def test_api_duplicate_academic_record(
    client: TestClient,
) -> None:
    student_id = create_student(client)
    create_record(client, student_id)

    response = client.post(
        records_url(student_id),
        json={"academic_year": 1, "semester": 1},
    )

    assert response.status_code == 409

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "ACADEMIC_RECORD_EXISTS"


def test_api_empty_academic_records(
    client: TestClient,
) -> None:
    student_id = create_student(client)

    response = client.get(records_url(student_id))

    assert response.status_code == 200
    assert response.json() == []


def test_api_list_missing_student(
    client: TestClient,
) -> None:
    response = client.get(records_url(str(uuid4())))

    assert response.status_code == 404

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "STUDENT_NOT_FOUND"


def test_api_list_records_chronologically(
    client: TestClient,
) -> None:
    student_id = create_student(client)

    create_record(client, student_id, 2, 1)
    create_record(client, student_id, 1, 2)
    create_record(client, student_id, 1, 1)

    response = client.get(records_url(student_id))

    assert response.status_code == 200

    periods = [(record["academic_year"], record["semester"]) for record in response.json()]

    assert periods == [(1, 1), (1, 2), (2, 1)]


def test_api_records_isolated_by_student(
    client: TestClient,
) -> None:
    first = create_student(client)
    second = create_student(client)

    create_record(client, first)
    create_record(client, second)

    response = client.get(records_url(first))

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["student_id"] == first


def test_api_update_academic_metrics(
    client: TestClient,
) -> None:
    student_id = create_student(client)

    record = create_record(
        client,
        student_id,
        metrics={"grade": 12, "approved": 4},
    )

    response = client.patch(
        f"{BASE_URL}/academic-records/{record.id}",
        json={"metrics": {"grade": 15}},
    )

    assert response.status_code == 200

    updated = AcademicRecordResponse.model_validate(
        response.json(),
    )

    assert updated.metrics == {"grade": 15}
    assert updated.academic_year == 1
    assert updated.semester == 1


def test_api_update_academic_period(
    client: TestClient,
) -> None:
    student_id = create_student(client)
    record = create_record(client, student_id)

    response = client.patch(
        f"{BASE_URL}/academic-records/{record.id}",
        json={"semester": 2},
    )

    assert response.status_code == 200
    assert response.json()["semester"] == 2


def test_api_update_duplicate_period(
    client: TestClient,
) -> None:
    student_id = create_student(client)

    create_record(client, student_id, 1, 1)
    second = create_record(client, student_id, 1, 2)

    response = client.patch(
        f"{BASE_URL}/academic-records/{second.id}",
        json={"semester": 1},
    )

    assert response.status_code == 409

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "ACADEMIC_RECORD_EXISTS"


def test_api_update_missing_record(
    client: TestClient,
) -> None:
    response = client.patch(
        f"{BASE_URL}/academic-records/{uuid4()}",
        json={"semester": 2},
    )

    assert response.status_code == 404

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "ACADEMIC_RECORD_NOT_FOUND"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"academic_year": 0, "semester": 1},
        {"academic_year": 1, "semester": 0},
        {"academic_year": 1, "semester": 1, "metrics": []},
        {"academic_year": 1, "semester": 1, "metrics": None},
        {"academic_year": 1, "semester": 1, "unknown": True},
    ],
)
def test_api_invalid_record_creation(
    client: TestClient,
    payload: dict,
) -> None:
    student_id = create_student(client)

    response = client.post(
        records_url(student_id),
        json=payload,
    )

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"semester": None},
        {"semester": 0},
        {"metrics": None},
        {"academic_year": 0},
    ],
)
def test_api_invalid_record_update(
    client: TestClient,
    payload: dict,
) -> None:
    student_id = create_student(client)
    record = create_record(client, student_id)

    response = client.patch(
        f"{BASE_URL}/academic-records/{record.id}",
        json=payload,
    )

    assert response.status_code == 422

    error = ErrorResponse.model_validate(response.json())
    assert error.code == "VALIDATION_ERROR"


def test_api_invalid_student_uuid(
    client: TestClient,
) -> None:
    response = client.get(records_url("invalid-uuid"))

    assert response.status_code == 422


def test_api_invalid_record_uuid(
    client: TestClient,
) -> None:
    response = client.patch(
        f"{BASE_URL}/academic-records/invalid-uuid",
        json={"semester": 2},
    )

    assert response.status_code == 422


def test_api_inactive_student_records(
    client: TestClient,
) -> None:
    student_id = create_student(client)

    response = client.delete(
        f"{BASE_URL}/students/{student_id}",
    )

    assert response.status_code == 204

    record = create_record(client, student_id)

    response = client.get(records_url(student_id))

    assert response.status_code == 200
    assert response.json()[0]["id"] == str(record.id)


def test_api_academic_record_openapi_contract(
    client: TestClient,
) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    collection = paths[f"{BASE_URL}/students/{{student_id}}/academic-records"]

    individual = paths[f"{BASE_URL}/academic-records/{{record_id}}"]

    assert "get" in collection
    assert "post" in collection
    assert "patch" in individual

    validation_schema = collection["post"]["responses"]["422"]["content"]["application/json"][
        "schema"
    ]

    assert validation_schema["$ref"].endswith(
        "/ErrorResponse",
    )
