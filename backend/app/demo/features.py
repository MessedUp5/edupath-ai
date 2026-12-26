from copy import deepcopy

from app.ml.interfaces import FeatureInput
from app.schemas.academic_record import AcademicRecordCreate

REQUIRED_METRICS = frozenset(
    {
        "curricular_units_enrolled",
        "curricular_units_approved",
        "curricular_units_evaluations",
        "curricular_units_grade",
        "curricular_units_without_evaluations",
    }
)


def build_demo_features(
    records: list[AcademicRecordCreate],
) -> FeatureInput:
    first_semester = next(
        (record for record in records if record.academic_year == 1 and record.semester == 1),
        None,
    )

    if first_semester is None:
        raise ValueError("First-semester academic record is required.")

    missing = REQUIRED_METRICS - first_semester.metrics.keys()

    if missing:
        raise ValueError(f"Missing academic metrics: {', '.join(sorted(missing))}")

    return {key: deepcopy(first_semester.metrics[key]) for key in sorted(REQUIRED_METRICS)}
