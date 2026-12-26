import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.demo.academic_records import generate_academic_records
from app.demo.features import build_demo_features
from app.demo.seeding import DemoSeeder
from app.demo.students import generate_students
from app.ml.registry import create_provider_registry
from app.models.academic_record import AcademicRecord
from app.models.ml_model import MLModel
from app.models.prediction import Prediction
from app.models.student import Student
from app.repositories.academic_record import AcademicRecordRepository
from app.repositories.student import StudentRepository
from app.schemas.prediction import PredictionRequest
from app.services.clustering import ClusteringService
from app.services.dashboard import DashboardService
from app.services.prediction import PredictionService


@pytest.fixture
def providers():
    return create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )


@pytest.fixture
def seeder(db_session, providers):
    return DemoSeeder(
        session=db_session,
        providers=providers,
    )


def count_rows(session, model):
    return session.scalar(
        select(func.count()).select_from(model),
    )


def test_seed_creates_expected_records(
    seeder,
    db_session,
):
    summary = seeder.seed(count=5)

    assert summary.students_created == 5
    assert summary.academic_records_created == 10
    assert summary.predictions_created == 15
    assert summary.models_initialized == 3

    assert count_rows(db_session, Student) == 5
    assert count_rows(db_session, AcademicRecord) == 10
    assert count_rows(db_session, MLModel) == 3
    assert count_rows(db_session, Prediction) == 15


def test_repeated_seeding_is_idempotent(
    seeder,
    db_session,
):
    seeder.seed(count=5)

    summary = seeder.seed(count=5)

    assert summary.students_created == 0
    assert summary.students_reused == 5
    assert summary.academic_records_created == 0
    assert summary.academic_records_reused == 10
    assert summary.predictions_created == 0
    assert summary.predictions_reused == 15

    assert count_rows(db_session, Student) == 5
    assert count_rows(db_session, AcademicRecord) == 10
    assert count_rows(db_session, Prediction) == 15


def test_increasing_student_count(
    seeder,
    db_session,
):
    seeder.seed(count=3)

    summary = seeder.seed(count=5)

    assert summary.students_created == 2
    assert summary.students_reused == 3
    assert summary.academic_records_created == 4
    assert summary.predictions_created == 6

    assert count_rows(db_session, Student) == 5
    assert count_rows(db_session, Prediction) == 15


def test_reducing_count_does_not_delete_records(
    seeder,
    db_session,
):
    seeder.seed(count=5)

    seeder.seed(count=2)

    assert count_rows(db_session, Student) == 5
    assert count_rows(db_session, AcademicRecord) == 10
    assert count_rows(db_session, Prediction) == 15


def test_existing_student_modifications_are_preserved(
    seeder,
    db_session,
):
    seeder.seed(count=1)

    repository = StudentRepository(db_session)

    student = repository.get_by_code("DEMO-000001")
    student.first_name = "Modified"
    student.programme = "Modified Programme"

    db_session.commit()

    seeder.seed(count=1)

    assert student.first_name == "Modified"
    assert student.programme == "Modified Programme"


def test_inactive_students_are_skipped(
    seeder,
    db_session,
):
    seeder.seed(count=1)

    student = StudentRepository(db_session).get_by_code(
        "DEMO-000001",
    )

    student.is_active = False
    db_session.commit()

    summary = seeder.seed(count=1)

    assert summary.students_skipped == 1
    assert summary.predictions_created == 0
    assert student.is_active is False


def test_unrelated_student_is_preserved(
    seeder,
    db_session,
):
    profile = generate_students(count=1)[0]

    profile.email = "unrelated@example.com"

    student = StudentRepository(db_session).create(
        profile,
    )

    db_session.commit()

    summary = seeder.seed(count=1)

    assert summary.students_skipped == 1
    assert summary.predictions_created == 0
    assert student.email == "unrelated@example.com"

    assert count_rows(db_session, AcademicRecord) == 0
    assert count_rows(db_session, Prediction) == 0


def test_missing_academic_records_are_created(
    seeder,
    db_session,
):
    profile = generate_students(count=1)[0]

    student = StudentRepository(db_session).create(
        profile,
    )

    record = generate_academic_records(
        profile.student_code,
    )[0]

    AcademicRecordRepository(db_session).create(
        student.id,
        record,
    )

    db_session.commit()

    summary = seeder.seed(count=1)

    assert summary.students_reused == 1
    assert summary.academic_records_reused == 1
    assert summary.academic_records_created == 1
    assert summary.predictions_created == 3


def test_partial_prediction_generation_is_resumed(
    seeder,
    db_session,
    providers,
):
    profile = generate_students(count=1)[0]

    student = StudentRepository(db_session).create(
        profile,
    )

    db_session.commit()

    records = generate_academic_records(
        profile.student_code,
    )

    service = PredictionService(
        session=db_session,
        providers=providers,
    )

    existing = service.predict_academic(
        PredictionRequest(
            student_id=student.id,
            features=build_demo_features(records),
        ),
    )

    summary = seeder.seed(count=1)

    assert summary.predictions_created == 2
    assert summary.predictions_reused == 1

    assert count_rows(db_session, Prediction) == 3

    assert (
        db_session.get(
            Prediction,
            existing.id,
        )
        is not None
    )


def test_modified_academic_metrics_are_preserved(
    seeder,
    db_session,
):
    seeder.seed(count=1)

    student = StudentRepository(db_session).get_by_code(
        "DEMO-000001",
    )

    record = AcademicRecordRepository(
        db_session,
    ).get_by_period(
        student.id,
        1,
        1,
    )

    record.metrics = {
        **record.metrics,
        "curricular_units_grade": 19.75,
    }

    db_session.commit()

    summary = seeder.seed(count=1)

    assert summary.academic_records_created == 0
    assert summary.predictions_created == 3
    assert record.metrics["curricular_units_grade"] == 19.75

    assert count_rows(db_session, Prediction) == 6


def test_additional_semesters_are_created(
    seeder,
    db_session,
):
    seeder.seed(
        count=2,
        semester_count=2,
    )

    summary = seeder.seed(
        count=2,
        semester_count=4,
    )

    assert summary.academic_records_created == 4
    assert summary.academic_records_reused == 4
    assert summary.predictions_created == 0

    assert count_rows(db_session, AcademicRecord) == 8


def test_dashboard_contains_seeded_data(
    seeder,
    db_session,
):
    seeder.seed(count=10)

    summary = DashboardService(db_session).get_summary()

    assert summary.students.total_students == 10
    assert summary.students.active_students == 10
    assert summary.predictions.total_predictions == 30
    assert summary.predictions.academic_predictions == 10
    assert summary.predictions.dropout_predictions == 10
    assert summary.predictions.clustering_predictions == 10
    assert summary.academic_risk.unassessed == 0
    assert summary.dropout_risk.unassessed == 0
    assert summary.includes_mock_predictions is True


def test_clusters_contain_seeded_students(
    seeder,
    db_session,
    providers,
):
    seeder.seed(count=10)

    service = ClusteringService(
        session=db_session,
        provider=providers.clustering,
    )

    distribution = service.get_distribution()

    assert distribution.total_students == 10

    assert sum(cluster.student_count for cluster in distribution.clusters) == 10


@pytest.mark.parametrize("count", [0, -1, 10001])
def test_invalid_count_does_not_write(
    seeder,
    db_session,
    count,
):
    with pytest.raises(ValueError):
        seeder.seed(count=count)

    assert count_rows(db_session, Student) == 0
    assert count_rows(db_session, MLModel) == 0


@pytest.mark.parametrize("semesters", [0, -1, 9])
def test_invalid_semesters_do_not_write(
    seeder,
    db_session,
    semesters,
):
    with pytest.raises(ValueError):
        seeder.seed(
            count=1,
            semester_count=semesters,
        )

    assert count_rows(db_session, Student) == 0
    assert count_rows(db_session, MLModel) == 0


def test_all_seeded_predictions_reference_mock_models(
    seeder,
    db_session,
):
    seeder.seed(count=3)

    models = db_session.scalars(
        select(MLModel),
    ).all()

    assert len(models) == 3

    assert all(model.is_mock for model in models)
