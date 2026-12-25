from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.repositories.academic_record import AcademicRecordRepository
from app.schemas.academic_record import (
    AcademicRecordCreate,
    AcademicRecordUpdate,
)
from app.schemas.student import StudentCreate
from app.services.academic_record import AcademicRecordService
from app.services.student import StudentService


def create_student(db_session: Session):
    return StudentService(db_session).create_student(
        StudentCreate(
            student_code=f"STU-{uuid4().hex}",
        ),
    )


def test_create_academic_record(db_session: Session) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    record = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
            metrics={
                "curricular_units_enrolled": 6,
                "curricular_units_approved": 5,
            },
        ),
    )

    assert record.student_id == student.id
    assert record.academic_year == 1
    assert record.semester == 1
    assert record.metrics["curricular_units_approved"] == 5
    assert record.created_at is not None

    repository = AcademicRecordRepository(db_session)
    assert repository.get_by_id(record.id) is not None


def test_create_record_missing_student(
    db_session: Session,
) -> None:
    service = AcademicRecordService(db_session)

    with pytest.raises(NotFoundError) as exc:
        service.create_record(
            uuid4(),
            AcademicRecordCreate(
                academic_year=1,
                semester=1,
            ),
        )

    assert exc.value.code == "STUDENT_NOT_FOUND"


def test_duplicate_academic_record(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    data = AcademicRecordCreate(
        academic_year=1,
        semester=1,
    )

    service.create_record(student.id, data)

    with pytest.raises(ConflictError) as exc:
        service.create_record(student.id, data)

    assert exc.value.code == "ACADEMIC_RECORD_EXISTS"


def test_same_period_different_students(
    db_session: Session,
) -> None:
    first = create_student(db_session)
    second = create_student(db_session)
    service = AcademicRecordService(db_session)

    data = AcademicRecordCreate(
        academic_year=1,
        semester=1,
    )

    first_record = service.create_record(first.id, data)
    second_record = service.create_record(second.id, data)

    assert first_record.id != second_record.id


def test_empty_academic_records(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    assert service.list_records(student.id) == []


def test_list_records_missing_student(
    db_session: Session,
) -> None:
    service = AcademicRecordService(db_session)

    with pytest.raises(NotFoundError) as exc:
        service.list_records(uuid4())

    assert exc.value.code == "STUDENT_NOT_FOUND"


def test_list_records_chronologically(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    for year, semester in [(2, 1), (1, 2), (1, 1)]:
        service.create_record(
            student.id,
            AcademicRecordCreate(
                academic_year=year,
                semester=semester,
            ),
        )

    records = service.list_records(student.id)

    periods = [(record.academic_year, record.semester) for record in records]

    assert periods == [(1, 1), (1, 2), (2, 1)]


def test_list_records_isolated_by_student(
    db_session: Session,
) -> None:
    first = create_student(db_session)
    second = create_student(db_session)
    service = AcademicRecordService(db_session)

    data = AcademicRecordCreate(
        academic_year=1,
        semester=1,
    )

    service.create_record(first.id, data)
    service.create_record(second.id, data)

    records = service.list_records(first.id)

    assert len(records) == 1
    assert records[0].student_id == first.id


def test_update_academic_metrics(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    record = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
            metrics={"grade": 12, "approved": 4},
        ),
    )

    updated = service.update_record(
        record.id,
        AcademicRecordUpdate(
            metrics={"grade": 15},
        ),
    )

    assert updated.metrics == {"grade": 15}
    assert updated.academic_year == 1
    assert updated.semester == 1


def test_clear_academic_metrics(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    record = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
            metrics={"grade": 12},
        ),
    )

    updated = service.update_record(
        record.id,
        AcademicRecordUpdate(metrics={}),
    )

    assert updated.metrics == {}


def test_update_academic_period(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    record = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
        ),
    )

    updated = service.update_record(
        record.id,
        AcademicRecordUpdate(semester=2),
    )

    assert updated.semester == 2
    assert updated.academic_year == 1


def test_update_same_academic_period(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    record = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
        ),
    )

    updated = service.update_record(
        record.id,
        AcademicRecordUpdate(semester=1),
    )

    assert updated.id == record.id
    assert updated.semester == 1


def test_update_duplicate_academic_period(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
        ),
    )

    second = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=2,
        ),
    )

    with pytest.raises(ConflictError) as exc:
        service.update_record(
            second.id,
            AcademicRecordUpdate(semester=1),
        )

    assert exc.value.code == "ACADEMIC_RECORD_EXISTS"


def test_update_missing_academic_record(
    db_session: Session,
) -> None:
    service = AcademicRecordService(db_session)

    with pytest.raises(NotFoundError) as exc:
        service.update_record(
            uuid4(),
            AcademicRecordUpdate(semester=2),
        )

    assert exc.value.code == "ACADEMIC_RECORD_NOT_FOUND"


def test_inactive_student_academic_records(
    db_session: Session,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    StudentService(db_session).deactivate_student(student.id)

    record = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
        ),
    )

    records = service.list_records(student.id)

    assert len(records) == 1
    assert records[0].id == record.id


def test_database_duplicate_constraint(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    student = create_student(db_session)
    service = AcademicRecordService(db_session)

    data = AcademicRecordCreate(
        academic_year=1,
        semester=1,
    )

    service.create_record(student.id, data)

    monkeypatch.setattr(
        service.repository,
        "get_by_period",
        lambda *args: None,
    )

    with pytest.raises(ConflictError) as exc:
        service.create_record(student.id, data)

    assert exc.value.code == "ACADEMIC_RECORD_EXISTS"

    recovered = service.create_record(
        student.id,
        AcademicRecordCreate(
            academic_year=1,
            semester=2,
        ),
    )

    assert recovered.semester == 2
