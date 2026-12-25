from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AcademicRecord, MLModel, Prediction, Student


def create_student(db: Session) -> Student:
    student = Student(
        student_code=f"TEST-{uuid4().hex}",
        first_name="Test",
        last_name="Student",
        programme="Computer Science",
    )

    db.add(student)
    db.flush()

    return student


def create_model(db: Session) -> MLModel:
    model = MLModel(
        name=f"Test Model {uuid4().hex}",
        model_type="dropout",
        version="0.1.0",
        is_mock=True,
    )

    db.add(model)
    db.flush()

    return model


def test_create_student(db_session: Session) -> None:
    student = create_student(db_session)
    student_id = student.id

    db_session.expire_all()

    saved = db_session.get(Student, student_id)

    assert saved is not None
    assert saved.first_name == "Test"
    assert saved.is_active is True
    assert saved.created_at is not None
    assert saved.updated_at is not None


def test_duplicate_student_code(db_session: Session) -> None:
    student = create_student(db_session)

    duplicate = Student(
        student_code=student.student_code,
    )

    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_create_academic_record(db_session: Session) -> None:
    student = create_student(db_session)

    record = AcademicRecord(
        student_id=student.id,
        academic_year=1,
        semester=1,
        metrics={
            "curricular_units_enrolled": 6,
            "curricular_units_approved": 4,
        },
    )

    db_session.add(record)
    db_session.flush()

    record_id = record.id
    db_session.expire_all()

    saved = db_session.get(AcademicRecord, record_id)

    assert saved is not None
    assert saved.metrics["curricular_units_enrolled"] == 6
    assert saved.metrics["curricular_units_approved"] == 4


def test_duplicate_academic_record(db_session: Session) -> None:
    student = create_student(db_session)

    for _ in range(2):
        db_session.add(
            AcademicRecord(
                student_id=student.id,
                academic_year=1,
                semester=1,
            )
        )

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_invalid_semester(db_session: Session) -> None:
    student = create_student(db_session)

    db_session.add(
        AcademicRecord(
            student_id=student.id,
            academic_year=1,
            semester=0,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_academic_record_foreign_key(db_session: Session) -> None:
    db_session.add(
        AcademicRecord(
            student_id=uuid4(),
            academic_year=1,
            semester=1,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_create_ml_model(db_session: Session) -> None:
    model = create_model(db_session)
    model_id = model.id

    db_session.expire_all()

    saved = db_session.get(MLModel, model_id)

    assert saved is not None
    assert saved.model_type == "dropout"
    assert saved.version == "0.1.0"
    assert saved.is_mock is True
    assert saved.is_active is True


def test_invalid_model_type(db_session: Session) -> None:
    db_session.add(
        MLModel(
            name="Invalid Model",
            model_type="unsupported",
            version="0.1.0",
        )
    )

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_prediction_persistence(db_session: Session) -> None:
    student = create_student(db_session)
    model = create_model(db_session)

    prediction = Prediction(
        student_id=student.id,
        model_id=model.id,
        input_features={
            "curricular_units_approved": 4,
        },
        result={
            "risk_level": "high",
            "probability": 0.82,
        },
        explanation={
            "features": [
                {
                    "name": "curricular_units_approved",
                    "impact": 0.35,
                }
            ]
        },
    )

    db_session.add(prediction)
    db_session.flush()

    prediction_id = prediction.id
    db_session.expire_all()

    saved = db_session.get(Prediction, prediction_id)

    assert saved is not None
    assert saved.result["risk_level"] == "high"
    assert saved.result["probability"] == 0.82
    assert saved.explanation is not None
    assert saved.created_at is not None


def test_student_deletion_restricted(db_session: Session) -> None:
    student = create_student(db_session)

    db_session.add(
        AcademicRecord(
            student_id=student.id,
            academic_year=1,
            semester=1,
        )
    )

    db_session.flush()
    db_session.delete(student)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()
