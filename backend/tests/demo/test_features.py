import pytest

from app.demo.academic_records import generate_academic_records
from app.demo.features import (
    REQUIRED_METRICS,
    build_demo_features,
)
from app.schemas.academic_record import AcademicRecordCreate

STUDENT_CODE = "DEMO-000001"


def test_features_contain_required_metrics():
    records = generate_academic_records(STUDENT_CODE)

    features = build_demo_features(records)

    assert set(features) == REQUIRED_METRICS


def test_features_use_first_semester():
    records = generate_academic_records(STUDENT_CODE)

    features = build_demo_features(records)

    assert features == records[0].metrics


def test_second_semester_is_excluded():
    records = generate_academic_records(STUDENT_CODE)

    original = build_demo_features(records)

    records[1].metrics["curricular_units_grade"] = 999

    assert build_demo_features(records) == original


def test_record_order_does_not_matter():
    records = generate_academic_records(STUDENT_CODE)

    assert build_demo_features(
        records,
    ) == build_demo_features(
        list(reversed(records)),
    )


def test_features_are_independent():
    records = generate_academic_records(STUDENT_CODE)

    features = build_demo_features(records)

    features["curricular_units_grade"] = 999

    assert records[0].metrics["curricular_units_grade"] != 999


def test_unrelated_metrics_are_excluded():
    records = generate_academic_records(STUDENT_CODE)

    records[0].metrics["unrelated_metric"] = 123

    features = build_demo_features(records)

    assert "unrelated_metric" not in features


def test_empty_academic_history():
    with pytest.raises(
        ValueError,
        match="First-semester academic record is required",
    ):
        build_demo_features([])


def test_missing_first_semester():
    records = generate_academic_records(STUDENT_CODE)

    with pytest.raises(
        ValueError,
        match="First-semester academic record is required",
    ):
        build_demo_features(records[1:])


@pytest.mark.parametrize(
    "metric",
    sorted(REQUIRED_METRICS),
)
def test_missing_required_metric(metric):
    records = generate_academic_records(STUDENT_CODE)

    del records[0].metrics[metric]

    with pytest.raises(
        ValueError,
        match="Missing academic metrics",
    ):
        build_demo_features(records)


def test_empty_metrics():
    records = [
        AcademicRecordCreate(
            academic_year=1,
            semester=1,
            metrics={},
        ),
    ]

    with pytest.raises(
        ValueError,
        match="Missing academic metrics",
    ):
        build_demo_features(records)


def test_features_are_reproducible():
    first = generate_academic_records(
        STUDENT_CODE,
        seed=42,
    )

    second = generate_academic_records(
        STUDENT_CODE,
        seed=42,
    )

    assert build_demo_features(
        first,
    ) == build_demo_features(
        second,
    )
