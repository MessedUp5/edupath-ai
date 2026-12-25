from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.student import Student
from app.repositories.student import StudentRepository
from app.schemas.common import PaginationMeta, PaginationParams
from app.schemas.student import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentUpdate,
)


class StudentService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = StudentRepository(session)

    def _get_student(self, student_id: UUID) -> Student:
        student = self.repository.get_by_id(student_id)

        if student is None:
            raise NotFoundError(
                code="STUDENT_NOT_FOUND",
                message="The requested student was not found.",
            )

        return student

    def _ensure_unique_code(
        self,
        student_code: str,
        exclude_id: UUID | None = None,
    ) -> None:
        existing = self.repository.get_by_code(student_code)

        if existing is not None and existing.id != exclude_id:
            raise ConflictError(
                code="STUDENT_CODE_EXISTS",
                message="A student with this code already exists.",
            )

    def _handle_integrity_error(
        self,
        exc: IntegrityError,
    ) -> None:
        self.session.rollback()

        diagnostic = getattr(exc.orig, "diag", None)
        constraint = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint == "uq_students_student_code":
            raise ConflictError(
                code="STUDENT_CODE_EXISTS",
                message="A student with this code already exists.",
            ) from exc

        raise exc

    def get_student(
        self,
        student_id: UUID,
    ) -> StudentResponse:
        student = self._get_student(student_id)

        return StudentResponse.model_validate(student)

    def list_students(
        self,
        pagination: PaginationParams,
        is_active: bool | None = None,
    ) -> StudentListResponse:
        students = self.repository.list_students(
            offset=pagination.offset,
            limit=pagination.page_size,
            is_active=is_active,
        )

        total = self.repository.count_students(
            is_active=is_active,
        )

        return StudentListResponse(
            items=[StudentResponse.model_validate(student) for student in students],
            pagination=PaginationMeta.from_total(
                pagination,
                total,
            ),
        )

    def create_student(
        self,
        data: StudentCreate,
    ) -> StudentResponse:
        self._ensure_unique_code(data.student_code)

        try:
            student = self.repository.create(data)
            response = StudentResponse.model_validate(student)
            self.session.commit()
        except IntegrityError as exc:
            self._handle_integrity_error(exc)
            raise
        except Exception:
            self.session.rollback()
            raise

        return response

    def update_student(
        self,
        student_id: UUID,
        data: StudentUpdate,
    ) -> StudentResponse:
        student = self._get_student(student_id)

        if data.student_code is not None:
            self._ensure_unique_code(
                data.student_code,
                exclude_id=student_id,
            )

        try:
            updated = self.repository.update(student, data)
            response = StudentResponse.model_validate(updated)
            self.session.commit()
        except IntegrityError as exc:
            self._handle_integrity_error(exc)
            raise
        except Exception:
            self.session.rollback()
            raise

        return response

    def deactivate_student(
        self,
        student_id: UUID,
    ) -> None:
        student = self._get_student(student_id)

        try:
            self.repository.deactivate(student)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
