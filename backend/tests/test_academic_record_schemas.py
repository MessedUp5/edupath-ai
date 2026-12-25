from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.models import AcademicRecord
from app.schemas.academic_record import (
    AcademicRecordCreate,
    AcademicRecordResponse,
    AcademicRecordUpdate,
)


def test_create_academic_record_minimal() -> None:
    record = AcademicRecordCreate(
        academic_year=1,
        semester=1,
    )

    assert record.academic_year == 1
    assert record.semester == 1
    assert record.metrics == {}


def test_create_academic_record_with_metrics() -> None:
    record = AcademicRecordCreate(
        academic_year=1,
        semester=2,
        metrics={
            "curricular_units_enrolled": 6,
            "curricular_units_approved": 4,
            "curricular_units_grade": 13.5,
        },
    )

    assert record.metrics["curricular_units_enrolled"] == 6
    assert record.metrics["curricular_units_approved"] == 4
    assert record.metrics["curricular_units_grade"] == 13.5


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"academic_year": 1},
        {"semester": 1},
        {"academic_year": 0, "semester": 1},
        {"academic_year": 1, "semester": 0},
        {"academic_year": -1, "semester": 1},
        {"academic_year": 1, "semester": -1},
        {
            "academic_year": 1,
            "semester": 1,
            "metrics": None,
        },
        {
            "academic_year": 1,
            "semester": 1,
            "metrics": [],
        },
        {
            "academic_year": 1,
            "semester": 1,
            "unknown_field": True,
        },
    ],
)
def test_invalid_academic_record_creation(values: dict) -> None:
    with pytest.raises(ValidationError):
        AcademicRecordCreate(**values)


def test_update_academic_record_metrics() -> None:
    update = AcademicRecordUpdate(
        metrics={
            "curricular_units_approved": 5,
        },
    )

    assert update.model_dump(exclude_unset=True) == {
        "metrics": {
            "curricular_units_approved": 5,
        },
    }


def test_update_academic_record_semester() -> None:
    update = AcademicRecordUpdate(semester=2)

    assert update.model_dump(exclude_unset=True) == {
        "semester": 2,
    }


def test_clear_academic_metrics() -> None:
    update = AcademicRecordUpdate(metrics={})

    assert update.model_dump(exclude_unset=True) == {
        "metrics": {},
    }


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"academic_year": None},
        {"semester": None},
        {"metrics": None},
        {"academic_year": 0},
        {"semester": 0},
        {"metrics": []},
        {"unknown_field": True},
    ],
)
def test_invalid_academic_record_update(values: dict) -> None:
    with pytest.raises(ValidationError):
        AcademicRecordUpdate(**values)


def test_academic_record_response_from_orm() -> None:
    now = datetime.now(UTC)

    record = AcademicRecord(
        id=uuid4(),
        student_id=uuid4(),
        academic_year=1,
        semester=1,
        metrics={
            "curricular_units_approved": 4,
        },
        created_at=now,
        updated_at=now,
    )

    response = AcademicRecordResponse.model_validate(record)

    assert response.id == record.id
    assert response.student_id == record.student_id
    assert response.academic_year == 1
    assert response.semester == 1
    assert response.metrics["curricular_units_approved"] == 4
    assert response.created_at == now
