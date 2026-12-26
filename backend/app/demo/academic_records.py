from hashlib import sha256
from random import Random

from app.demo.students import DEFAULT_RANDOM_SEED
from app.schemas.academic_record import AcademicRecordCreate

DEFAULT_SEMESTER_COUNT = 2
SEMESTERS_PER_YEAR = 2
MAX_SEMESTER_COUNT = 8


def create_student_rng(
    student_code: str,
    seed: int,
) -> Random:
    material = (f"academic-records:{seed}:{student_code}").encode()

    digest = sha256(material).digest()

    return Random(
        int.from_bytes(digest, byteorder="big"),
    )


def generate_academic_records(
    student_code: str,
    seed: int = DEFAULT_RANDOM_SEED,
    semester_count: int = DEFAULT_SEMESTER_COUNT,
) -> list[AcademicRecordCreate]:
    if not student_code.strip():
        raise ValueError("Student code must not be empty.")

    if not 1 <= semester_count <= MAX_SEMESTER_COUNT:
        raise ValueError(f"Semester count must be between 1 and {MAX_SEMESTER_COUNT}.")

    rng = create_student_rng(
        student_code,
        seed,
    )

    records = []

    for index in range(semester_count):
        academic_year = index // SEMESTERS_PER_YEAR + 1
        semester = index % SEMESTERS_PER_YEAR + 1

        enrolled = rng.randint(4, 8)

        without_evaluations = rng.randint(
            0,
            min(2, enrolled),
        )

        evaluated_units = enrolled - without_evaluations

        approved = rng.randint(
            0,
            evaluated_units,
        )

        evaluations = rng.randint(
            evaluated_units,
            evaluated_units * 3,
        )

        if approved == 0:
            grade = 0.0
        else:
            grade = round(
                rng.uniform(10.0, 20.0),
                2,
            )

        record = AcademicRecordCreate(
            academic_year=academic_year,
            semester=semester,
            metrics={
                "curricular_units_enrolled": enrolled,
                "curricular_units_approved": approved,
                "curricular_units_evaluations": evaluations,
                "curricular_units_grade": grade,
                "curricular_units_without_evaluations": (without_evaluations),
            },
        )

        records.append(record)

    return records
