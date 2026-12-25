from typing import Never
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.academic_record import AcademicRecord
from app.repositories.academic_record import AcademicRecordRepository
from app.repositories.student import StudentRepository
from app.schemas.academic_record import (
    AcademicRecordCreate,
    AcademicRecordResponse,
    AcademicRecordUpdate,
)


class AcademicRecordService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = AcademicRecordRepository(session)
        self.student_repository = StudentRepository(session)

    def _ensure_student_exists(
        self,
        student_id: UUID,
    ) -> None:
        if self.student_repository.get_by_id(student_id) is None:
            raise NotFoundError(
                code="STUDENT_NOT_FOUND",
                message="The requested student was not found.",
            )

    def _get_record(
        self,
        record_id: UUID,
    ) -> AcademicRecord:
        record = self.repository.get_by_id(record_id)

        if record is None:
            raise NotFoundError(
                code="ACADEMIC_RECORD_NOT_FOUND",
                message="The requested academic record was not found.",
            )

        return record

    def _ensure_unique_period(
        self,
        student_id: UUID,
        academic_year: int,
        semester: int,
        exclude_id: UUID | None = None,
    ) -> None:
        existing = self.repository.get_by_period(
            student_id,
            academic_year,
            semester,
        )

        if existing is not None and existing.id != exclude_id:
            raise ConflictError(
                code="ACADEMIC_RECORD_EXISTS",
                message="An academic record already exists for this period.",
            )

    def _handle_integrity_error(
        self,
        exc: IntegrityError,
    ) -> Never:
        self.session.rollback()

        diagnostic = getattr(exc.orig, "diag", None)
        constraint = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint == "uq_academic_records_student_year_semester":
            raise ConflictError(
                code="ACADEMIC_RECORD_EXISTS",
                message="An academic record already exists for this period.",
            ) from exc

        raise exc

    def list_records(
        self,
        student_id: UUID,
    ) -> list[AcademicRecordResponse]:
        self._ensure_student_exists(student_id)

        records = self.repository.list_by_student(student_id)

        return [AcademicRecordResponse.model_validate(record) for record in records]

    def create_record(
        self,
        student_id: UUID,
        data: AcademicRecordCreate,
    ) -> AcademicRecordResponse:
        self._ensure_student_exists(student_id)

        self._ensure_unique_period(
            student_id,
            data.academic_year,
            data.semester,
        )

        try:
            record = self.repository.create(student_id, data)
            response = AcademicRecordResponse.model_validate(record)
            self.session.commit()
        except IntegrityError as exc:
            self._handle_integrity_error(exc)
        except Exception:
            self.session.rollback()
            raise

        return response

    def update_record(
        self,
        record_id: UUID,
        data: AcademicRecordUpdate,
    ) -> AcademicRecordResponse:
        record = self._get_record(record_id)

        academic_year = (
            data.academic_year if data.academic_year is not None else record.academic_year
        )

        semester = data.semester if data.semester is not None else record.semester

        self._ensure_unique_period(
            record.student_id,
            academic_year,
            semester,
            exclude_id=record.id,
        )

        try:
            updated = self.repository.update(record, data)
            response = AcademicRecordResponse.model_validate(updated)
            self.session.commit()
        except IntegrityError as exc:
            self._handle_integrity_error(exc)
        except Exception:
            self.session.rollback()
            raise

        return response
