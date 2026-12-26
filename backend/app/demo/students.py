from random import Random

from app.schemas.student import StudentCreate

DEFAULT_STUDENT_COUNT = 100
DEFAULT_RANDOM_SEED = 42
MAX_STUDENT_COUNT = 10_000

DEMO_STUDENT_PREFIX = "DEMO-"

PROGRAMMES = (
    "Computer Science",
    "Software Engineering",
    "Information Systems",
    "Data Science",
    "Business Management",
    "Information Technology",
)


def generate_students(
    count: int = DEFAULT_STUDENT_COUNT,
    seed: int = DEFAULT_RANDOM_SEED,
) -> list[StudentCreate]:
    if not 1 <= count <= MAX_STUDENT_COUNT:
        raise ValueError(f"Student count must be between 1 and {MAX_STUDENT_COUNT}.")

    rng = Random(seed)

    students = []

    for index in range(1, count + 1):
        student_code = f"{DEMO_STUDENT_PREFIX}{index:06d}"

        student = StudentCreate(
            student_code=student_code,
            first_name="Demo",
            last_name=f"Student {index:06d}",
            email=(f"student{index:06d}@example.com"),
            programme=rng.choice(PROGRAMMES),
        )

        students.append(student)

    return students
