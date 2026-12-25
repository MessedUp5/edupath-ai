from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.models import Student
from app.schemas.common import PaginationMeta, PaginationParams
from app.schemas.student import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentUpdate,
)


def test_create_student_minimal() -> None:
    student = StudentCreate(student_code="STU-001")

    assert student.student_code == "STU-001"
    assert student.first_name is None
    assert student.email is None


def test_create_student_full() -> None:
    student = StudentCreate(
        student_code="STU-001",
        first_name="Demo",
        last_name="Student",
        email="student@example.com",
        programme="Computer Science",
    )

    assert student.first_name == "Demo"
    assert student.email == "student@example.com"


def test_student_code_whitespace() -> None:
    student = StudentCreate(student_code="  STU-001  ")

    assert student.student_code == "STU-001"


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"student_code": ""},
        {"student_code": "   "},
        {"student_code": "X" * 65},
        {"student_code": "STU-001", "first_name": "X" * 101},
        {"student_code": "STU-001", "email": "invalid-email"},
        {"student_code": "STU-001", "programme": "X" * 151},
        {"student_code": "STU-001", "unknown_field": True},
    ],
)
def test_invalid_student_creation(values: dict) -> None:
    with pytest.raises(ValidationError):
        StudentCreate(**values)


def test_partial_student_update() -> None:
    update = StudentUpdate(programme="Software Engineering")

    assert update.model_dump(exclude_unset=True) == {
        "programme": "Software Engineering",
    }


def test_clear_optional_field() -> None:
    update = StudentUpdate(email=None)

    assert update.model_dump(exclude_unset=True) == {
        "email": None,
    }


def test_deactivate_student() -> None:
    update = StudentUpdate(is_active=False)

    assert update.model_dump(exclude_unset=True) == {
        "is_active": False,
    }


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"student_code": None},
        {"is_active": None},
        {"student_code": ""},
        {"email": "invalid-email"},
        {"unknown_field": True},
    ],
)
def test_invalid_student_update(values: dict) -> None:
    with pytest.raises(ValidationError):
        StudentUpdate(**values)


def test_student_response_from_orm() -> None:
    now = datetime.now(UTC)

    student = Student(
        id=uuid4(),
        student_code="STU-001",
        first_name="Demo",
        last_name="Student",
        is_active=True,
        created_at=now,
        updated_at=now,
    )

    response = StudentResponse.model_validate(student)

    assert response.id == student.id
    assert response.student_code == "STU-001"
    assert response.is_active is True


def test_student_list_response() -> None:
    response = StudentListResponse(
        items=[],
        pagination=PaginationMeta.from_total(
            PaginationParams(),
            0,
        ),
    )

    assert response.items == []
    assert response.pagination.total_items == 0
    assert response.pagination.total_pages == 0
