from uuid import uuid4

from sqlalchemy.orm import Session

from app.repositories.student import StudentRepository
from app.schemas.student import StudentCreate, StudentUpdate


def create_student(
    repository: StudentRepository,
    **kwargs,
):
    return repository.create(
        StudentCreate(
            student_code=f"STU-{uuid4().hex}",
            **kwargs,
        ),
    )


def test_repository_create_student(db_session: Session) -> None:
    repository = StudentRepository(db_session)

    student = create_student(
        repository,
        first_name="Demo",
        last_name="Student",
        programme="Computer Science",
    )

    assert student.id is not None
    assert student.first_name == "Demo"
    assert student.last_name == "Student"
    assert student.programme == "Computer Science"
    assert student.is_active is True
    assert student.created_at is not None
    assert student.updated_at is not None


def test_repository_get_by_id(db_session: Session) -> None:
    repository = StudentRepository(db_session)
    student = create_student(repository)

    result = repository.get_by_id(student.id)

    assert result is not None
    assert result.id == student.id


def test_repository_get_missing_id(db_session: Session) -> None:
    repository = StudentRepository(db_session)

    assert repository.get_by_id(uuid4()) is None


def test_repository_get_by_code(db_session: Session) -> None:
    repository = StudentRepository(db_session)
    student = create_student(repository)

    result = repository.get_by_code(student.student_code)

    assert result is not None
    assert result.id == student.id


def test_repository_get_missing_code(db_session: Session) -> None:
    repository = StudentRepository(db_session)

    assert repository.get_by_code("NONEXISTENT") is None


def test_repository_list_students(db_session: Session) -> None:
    repository = StudentRepository(db_session)

    first = create_student(repository)
    second = create_student(repository)

    students = repository.list_students()

    student_ids = {student.id for student in students}

    assert first.id in student_ids
    assert second.id in student_ids


def test_repository_pagination(db_session: Session) -> None:
    repository = StudentRepository(db_session)

    for _ in range(5):
        create_student(repository)

    first_page = repository.list_students(offset=0, limit=2)
    second_page = repository.list_students(offset=2, limit=2)
    third_page = repository.list_students(offset=4, limit=2)

    assert len(first_page) == 2
    assert len(second_page) == 2
    assert len(third_page) == 1

    student_ids = {student.id for student in first_page + second_page + third_page}

    assert len(student_ids) == 5


def test_repository_count_students(db_session: Session) -> None:
    repository = StudentRepository(db_session)

    initial_count = repository.count_students()

    create_student(repository)
    create_student(repository)

    assert repository.count_students() == initial_count + 2


def test_repository_update_student(db_session: Session) -> None:
    repository = StudentRepository(db_session)

    student = create_student(
        repository,
        first_name="Demo",
        programme="Computer Science",
    )

    updated = repository.update(
        student,
        StudentUpdate(programme="Software Engineering"),
    )

    assert updated.id == student.id
    assert updated.programme == "Software Engineering"
    assert updated.first_name == "Demo"


def test_repository_clear_optional_field(
    db_session: Session,
) -> None:
    repository = StudentRepository(db_session)

    student = create_student(
        repository,
        email="student@example.com",
    )

    updated = repository.update(
        student,
        StudentUpdate(email=None),
    )

    assert updated.email is None


def test_repository_deactivate_student(
    db_session: Session,
) -> None:
    repository = StudentRepository(db_session)
    student = create_student(repository)

    repository.deactivate(student)

    result = repository.get_by_id(student.id)

    assert result is not None
    assert result.is_active is False


def test_repository_filter_active_students(
    db_session: Session,
) -> None:
    repository = StudentRepository(db_session)

    active = create_student(repository)
    inactive = create_student(repository)

    repository.deactivate(inactive)

    active_students = repository.list_students(is_active=True)
    inactive_students = repository.list_students(is_active=False)

    active_ids = {student.id for student in active_students}
    inactive_ids = {student.id for student in inactive_students}

    assert active.id in active_ids
    assert inactive.id not in active_ids
    assert inactive.id in inactive_ids
    assert active.id not in inactive_ids


def test_repository_count_by_active_status(
    db_session: Session,
) -> None:
    repository = StudentRepository(db_session)

    initial_active = repository.count_students(is_active=True)
    initial_inactive = repository.count_students(is_active=False)

    create_student(repository)
    inactive = create_student(repository)

    repository.deactivate(inactive)

    assert repository.count_students(is_active=True) == initial_active + 1
    assert repository.count_students(is_active=False) == initial_inactive + 1
