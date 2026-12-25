from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.repositories.student import StudentRepository
from app.schemas.common import PaginationParams
from app.schemas.student import (
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)
from app.services.student import StudentService


def create_student(
    service: StudentService,
    **kwargs,
) -> StudentResponse:
    return service.create_student(
        StudentCreate(
            student_code=f"STU-{uuid4().hex}",
            **kwargs,
        ),
    )


def test_service_create_student(db_session: Session) -> None:
    service = StudentService(db_session)

    student = create_student(
        service,
        first_name="Demo",
        programme="Computer Science",
    )

    assert isinstance(student, StudentResponse)
    assert student.first_name == "Demo"
    assert student.programme == "Computer Science"
    assert student.is_active is True

    repository = StudentRepository(db_session)
    assert repository.get_by_id(student.id) is not None


def test_service_duplicate_student_code(
    db_session: Session,
) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    with pytest.raises(ConflictError) as exc:
        service.create_student(
            StudentCreate(
                student_code=student.student_code,
            ),
        )

    assert exc.value.code == "STUDENT_CODE_EXISTS"
    assert exc.value.status_code == 409


def test_service_get_student(db_session: Session) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    result = service.get_student(student.id)

    assert result.id == student.id
    assert result.student_code == student.student_code


def test_service_get_missing_student(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    with pytest.raises(NotFoundError) as exc:
        service.get_student(uuid4())

    assert exc.value.code == "STUDENT_NOT_FOUND"
    assert exc.value.status_code == 404


def test_service_empty_student_list(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    result = service.list_students(PaginationParams())

    assert result.items == []
    assert result.pagination.total_items == 0
    assert result.pagination.total_pages == 0


def test_service_paginated_students(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    for _ in range(5):
        create_student(service)

    result = service.list_students(
        PaginationParams(page=2, page_size=2),
    )

    assert len(result.items) == 2
    assert result.pagination.page == 2
    assert result.pagination.page_size == 2
    assert result.pagination.total_items == 5
    assert result.pagination.total_pages == 3


def test_service_filter_active_students(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    active = create_student(service)
    inactive = create_student(service)

    service.deactivate_student(inactive.id)

    result = service.list_students(
        PaginationParams(),
        is_active=True,
    )

    assert result.pagination.total_items == 1
    assert result.items[0].id == active.id


def test_service_filter_inactive_students(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    create_student(service)
    inactive = create_student(service)

    service.deactivate_student(inactive.id)

    result = service.list_students(
        PaginationParams(),
        is_active=False,
    )

    assert result.pagination.total_items == 1
    assert result.items[0].id == inactive.id


def test_service_update_student(db_session: Session) -> None:
    service = StudentService(db_session)

    student = create_student(
        service,
        first_name="Demo",
        programme="Computer Science",
    )

    updated = service.update_student(
        student.id,
        StudentUpdate(programme="Software Engineering"),
    )

    assert updated.programme == "Software Engineering"
    assert updated.first_name == "Demo"
    assert updated.id == student.id


def test_service_update_student_code(
    db_session: Session,
) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    new_code = f"NEW-{uuid4().hex}"

    updated = service.update_student(
        student.id,
        StudentUpdate(student_code=new_code),
    )

    assert updated.student_code == new_code


def test_service_update_same_student_code(
    db_session: Session,
) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    updated = service.update_student(
        student.id,
        StudentUpdate(student_code=student.student_code),
    )

    assert updated.student_code == student.student_code


def test_service_update_duplicate_student_code(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    first = create_student(service)
    second = create_student(service)

    with pytest.raises(ConflictError) as exc:
        service.update_student(
            second.id,
            StudentUpdate(student_code=first.student_code),
        )

    assert exc.value.code == "STUDENT_CODE_EXISTS"

    unchanged = service.get_student(second.id)
    assert unchanged.student_code == second.student_code


def test_service_update_missing_student(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    with pytest.raises(NotFoundError):
        service.update_student(
            uuid4(),
            StudentUpdate(programme="Computer Science"),
        )


def test_service_clear_optional_field(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    student = create_student(
        service,
        email="student@example.com",
    )

    updated = service.update_student(
        student.id,
        StudentUpdate(email=None),
    )

    assert updated.email is None


def test_service_deactivate_student(
    db_session: Session,
) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    service.deactivate_student(student.id)

    result = service.get_student(student.id)

    assert result.is_active is False


def test_service_repeated_deactivation(
    db_session: Session,
) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    service.deactivate_student(student.id)
    service.deactivate_student(student.id)

    assert service.get_student(student.id).is_active is False


def test_service_deactivate_missing_student(
    db_session: Session,
) -> None:
    service = StudentService(db_session)

    with pytest.raises(NotFoundError):
        service.deactivate_student(uuid4())


def test_service_reactivate_student(
    db_session: Session,
) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    service.deactivate_student(student.id)

    updated = service.update_student(
        student.id,
        StudentUpdate(is_active=True),
    )

    assert updated.is_active is True


def test_service_database_duplicate_constraint(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = StudentService(db_session)
    student = create_student(service)

    monkeypatch.setattr(
        service.repository,
        "get_by_code",
        lambda code: None,
    )

    with pytest.raises(ConflictError) as exc:
        service.create_student(
            StudentCreate(
                student_code=student.student_code,
            ),
        )

    assert exc.value.code == "STUDENT_CODE_EXISTS"

    recovered = create_student(service)

    assert recovered.id is not None
    assert recovered.id != student.id
