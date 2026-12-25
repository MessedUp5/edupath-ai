from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.academic_record import AcademicRecord
from app.schemas.academic_record import (
    AcademicRecordCreate,
    AcademicRecordUpdate,
)


class AcademicRecordRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(
        self,
        record_id: UUID,
    ) -> AcademicRecord | None:
        return self.session.get(AcademicRecord, record_id)

    def get_by_period(
        self,
        student_id: UUID,
        academic_year: int,
        semester: int,
    ) -> AcademicRecord | None:
        statement = select(AcademicRecord).where(
            AcademicRecord.student_id == student_id,
            AcademicRecord.academic_year == academic_year,
            AcademicRecord.semester == semester,
        )

        return self.session.scalar(statement)

    def list_by_student(
        self,
        student_id: UUID,
    ) -> list[AcademicRecord]:
        statement = (
            select(AcademicRecord)
            .where(AcademicRecord.student_id == student_id)
            .order_by(
                AcademicRecord.academic_year.asc(),
                AcademicRecord.semester.asc(),
            )
        )

        return list(self.session.scalars(statement).all())

    def create(
        self,
        student_id: UUID,
        data: AcademicRecordCreate,
    ) -> AcademicRecord:
        record = AcademicRecord(
            student_id=student_id,
            **data.model_dump(),
        )

        self.session.add(record)
        self.session.flush()
        self.session.refresh(record)

        return record

    def update(
        self,
        record: AcademicRecord,
        data: AcademicRecordUpdate,
    ) -> AcademicRecord:
        changes = data.model_dump(exclude_unset=True)

        for field, value in changes.items():
            setattr(record, field, value)

        self.session.flush()
        self.session.refresh(record)

        return record
