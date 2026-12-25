from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.student import Student
from app.schemas.student import StudentCreate, StudentUpdate


class StudentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, student_id: UUID) -> Student | None:
        return self.session.get(Student, student_id)

    def get_by_code(self, student_code: str) -> Student | None:
        statement = select(Student).where(
            Student.student_code == student_code,
        )

        return self.session.scalar(statement)

    def list_students(
        self,
        offset: int = 0,
        limit: int = 20,
        is_active: bool | None = None,
    ) -> list[Student]:
        statement = select(Student)

        if is_active is not None:
            statement = statement.where(
                Student.is_active == is_active,
            )

        statement = (
            statement.order_by(Student.created_at.desc(), Student.id.desc())
            .offset(offset)
            .limit(limit)
        )

        return list(self.session.scalars(statement).all())

    def count_students(
        self,
        is_active: bool | None = None,
    ) -> int:
        statement = select(func.count()).select_from(Student)

        if is_active is not None:
            statement = statement.where(
                Student.is_active == is_active,
            )

        return self.session.scalar(statement) or 0

    def create(self, data: StudentCreate) -> Student:
        student = Student(**data.model_dump())

        self.session.add(student)
        self.session.flush()
        self.session.refresh(student)

        return student

    def update(
        self,
        student: Student,
        data: StudentUpdate,
    ) -> Student:
        changes = data.model_dump(exclude_unset=True)

        for field, value in changes.items():
            setattr(student, field, value)

        self.session.flush()
        self.session.refresh(student)

        return student

    def deactivate(self, student: Student) -> Student:
        student.is_active = False

        self.session.flush()
        self.session.refresh(student)

        return student
