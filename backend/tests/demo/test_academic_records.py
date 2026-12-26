import pytest

from app.demo.academic_records import (
    DEFAULT_SEMESTER_COUNT,
    MAX_SEMESTER_COUNT,
    generate_academic_records,
)
from app.schemas.academic_record import AcademicRecordCreate

STUDENT_CODE = "DEMO-000001"

EXPECTED_METRICS = {
    "curricular_units_enrolled",
    "curricular_units_approved",
    "curricular_units_evaluations",
    "curricular_units_grade",
    "curricular_units_without_evaluations",
}


def test_default_semester_count():
    records = generate_academic_records(STUDENT_CODE)

    assert len(records) == DEFAULT_SEMESTER_COUNT


@pytest.mark.parametrize(
    "count",
    [1, 2, 4, 6, 8],
)
def test_configurable_semester_count(count):
    records = generate_academic_records(
        STUDENT_CODE,
        semester_count=count,
    )

    assert len(records) == count


def test_records_use_api_schema():
    records = generate_academic_records(STUDENT_CODE)

    assert all(isinstance(record, AcademicRecordCreate) for record in records)


def test_default_academic_periods():
    records = generate_academic_records(STUDENT_CODE)

    assert [(record.academic_year, record.semester) for record in records] == [
        (1, 1),
        (1, 2),
    ]


def test_multiple_academic_years():
    records = generate_academic_records(
        STUDENT_CODE,
        semester_count=6,
    )

    assert [(record.academic_year, record.semester) for record in records] == [
        (1, 1),
        (1, 2),
        (2, 1),
        (2, 2),
        (3, 1),
        (3, 2),
    ]


def test_academic_periods_are_unique():
    records = generate_academic_records(
        STUDENT_CODE,
        semester_count=MAX_SEMESTER_COUNT,
    )

    periods = {(record.academic_year, record.semester) for record in records}

    assert len(periods) == MAX_SEMESTER_COUNT


def test_expected_metric_fields():
    records = generate_academic_records(STUDENT_CODE)

    for record in records:
        assert set(record.metrics) == EXPECTED_METRICS


@pytest.mark.parametrize("seed", [1, 42, 99, 100, 2026])
def test_metric_consistency(seed):
    for index in range(1, 101):
        records = generate_academic_records(
            f"DEMO-{index:06d}",
            seed=seed,
        )

        for record in records:
            metrics = record.metrics

            enrolled = metrics["curricular_units_enrolled"]
            approved = metrics["curricular_units_approved"]
            evaluations = metrics["curricular_units_evaluations"]
            grade = metrics["curricular_units_grade"]

            without_evaluations = metrics["curricular_units_without_evaluations"]

            evaluated = enrolled - without_evaluations

            assert 4 <= enrolled <= 8
            assert 0 <= without_evaluations <= enrolled
            assert 0 <= approved <= evaluated
            assert evaluated <= evaluations <= evaluated * 3
            assert 0 <= grade <= 20

            if approved == 0:
                assert grade == 0
            else:
                assert 10 <= grade <= 20


def test_same_seed_is_reproducible():
    first = generate_academic_records(
        STUDENT_CODE,
        seed=42,
    )

    second = generate_academic_records(
        STUDENT_CODE,
        seed=42,
    )

    assert first == second


def test_different_seeds_produce_variation():
    first = generate_academic_records(
        STUDENT_CODE,
        seed=42,
    )

    second = generate_academic_records(
        STUDENT_CODE,
        seed=99,
    )

    assert first != second


def test_different_students_produce_variation():
    first = generate_academic_records(
        "DEMO-000001",
    )

    second = generate_academic_records(
        "DEMO-000002",
    )

    assert first != second


def test_increasing_semesters_preserves_records():
    first = generate_academic_records(
        STUDENT_CODE,
        semester_count=2,
    )

    second = generate_academic_records(
        STUDENT_CODE,
        semester_count=4,
    )

    assert first == second[:2]


def test_records_are_independent():
    records = generate_academic_records(STUDENT_CODE)

    original = records[1].metrics.copy()

    records[0].metrics["curricular_units_grade"] = 99

    assert records[1].metrics == original


def test_records_are_json_serializable():
    records = generate_academic_records(STUDENT_CODE)

    for record in records:
        restored = AcademicRecordCreate.model_validate_json(
            record.model_dump_json(),
        )

        assert restored == record


@pytest.mark.parametrize(
    "count",
    [0, -1, MAX_SEMESTER_COUNT + 1],
)
def test_invalid_semester_counts(count):
    with pytest.raises(
        ValueError,
        match="Semester count must be between",
    ):
        generate_academic_records(
            STUDENT_CODE,
            semester_count=count,
        )


@pytest.mark.parametrize(
    "student_code",
    ["", " ", "   "],
)
def test_empty_student_code(student_code):
    with pytest.raises(
        ValueError,
        match="Student code must not be empty",
    ):
        generate_academic_records(student_code)
