import pytest

from app.demo.students import (
    DEFAULT_RANDOM_SEED,
    DEFAULT_STUDENT_COUNT,
    DEMO_STUDENT_PREFIX,
    MAX_STUDENT_COUNT,
    PROGRAMMES,
    generate_students,
)
from app.schemas.student import StudentCreate


def test_default_student_count():
    students = generate_students()

    assert len(students) == DEFAULT_STUDENT_COUNT


@pytest.mark.parametrize(
    "count",
    [1, 10, 25, 100, 250],
)
def test_configurable_student_count(count):
    students = generate_students(count=count)

    assert len(students) == count


def test_generated_students_use_api_schema():
    students = generate_students(count=10)

    assert all(isinstance(student, StudentCreate) for student in students)


def test_student_codes_are_unique():
    students = generate_students(count=100)

    codes = {student.student_code for student in students}

    assert len(codes) == 100


def test_student_codes_use_demo_prefix():
    students = generate_students(count=10)

    assert all(
        student.student_code.startswith(
            DEMO_STUDENT_PREFIX,
        )
        for student in students
    )


def test_student_code_format():
    students = generate_students(count=3)

    assert [student.student_code for student in students] == [
        "DEMO-000001",
        "DEMO-000002",
        "DEMO-000003",
    ]


def test_student_names_are_synthetic():
    students = generate_students(count=10)

    assert all(student.first_name == "Demo" for student in students)

    assert all(student.last_name.startswith("Student ") for student in students)


def test_student_emails_are_unique():
    students = generate_students(count=100)

    emails = {student.email for student in students}

    assert len(emails) == 100


def test_student_emails_use_reserved_domain():
    students = generate_students(count=10)

    assert all(student.email.endswith("@example.com") for student in students)


def test_programmes_are_valid():
    students = generate_students(count=100)

    assert all(student.programme in PROGRAMMES for student in students)


def test_multiple_programmes_are_generated():
    students = generate_students(count=100)

    programmes = {student.programme for student in students}

    assert len(programmes) > 1


def test_same_seed_produces_identical_students():
    first = generate_students(
        count=100,
        seed=DEFAULT_RANDOM_SEED,
    )

    second = generate_students(
        count=100,
        seed=DEFAULT_RANDOM_SEED,
    )

    assert first == second


def test_different_seeds_produce_variation():
    first = generate_students(
        count=100,
        seed=42,
    )

    second = generate_students(
        count=100,
        seed=99,
    )

    assert first != second


def test_student_codes_are_stable_across_seeds():
    first = generate_students(
        count=10,
        seed=42,
    )

    second = generate_students(
        count=10,
        seed=99,
    )

    assert [student.student_code for student in first] == [
        student.student_code for student in second
    ]


def test_increasing_count_preserves_existing_profiles():
    first = generate_students(
        count=10,
        seed=42,
    )

    second = generate_students(
        count=20,
        seed=42,
    )

    assert first == second[:10]


@pytest.mark.parametrize(
    "count",
    [0, -1, -100, MAX_STUDENT_COUNT + 1],
)
def test_invalid_student_counts(count):
    with pytest.raises(
        ValueError,
        match="Student count must be between",
    ):
        generate_students(count=count)


def test_generated_profiles_are_independent():
    students = generate_students(count=2)

    students[0].first_name = "Changed"

    assert students[1].first_name == "Demo"


def test_generated_students_are_json_serializable():
    students = generate_students(count=10)

    for student in students:
        serialized = student.model_dump_json()

        restored = StudentCreate.model_validate_json(
            serialized,
        )

        assert restored == student
