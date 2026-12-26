from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.exceptions import BadRequestError, NotFoundError
from app.demo.academic_records import generate_academic_records
from app.demo.features import build_demo_features
from app.demo.predictions import DemoPredictionGenerator
from app.demo.students import generate_students
from app.ml.registry import create_provider_registry
from app.models.prediction import Prediction
from app.repositories.student import StudentRepository
from app.services.clustering import ClusteringService
from app.services.dashboard import DashboardService


@pytest.fixture
def providers():
    return create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )


@pytest.fixture
def student(db_session):
    profile = generate_students(count=1)[0]

    student = StudentRepository(db_session).create(
        profile,
    )

    db_session.commit()

    return student


@pytest.fixture
def records(student):
    return generate_academic_records(
        student.student_code,
    )


@pytest.fixture
def generator(db_session, providers):
    return DemoPredictionGenerator(
        session=db_session,
        providers=providers,
    )


def test_generate_all_prediction_types(
    generator,
    student,
    records,
):
    bundle = generator.generate(student.id, records)

    assert bundle.academic.model.model_type == "academic"
    assert bundle.dropout.model.model_type == "dropout"
    assert bundle.clustering.model.model_type == "clustering"


def test_all_predictions_are_mock(
    generator,
    student,
    records,
):
    bundle = generator.generate(student.id, records)

    assert bundle.academic.model.is_mock is True
    assert bundle.dropout.model.is_mock is True
    assert bundle.clustering.model.is_mock is True


def test_predictions_are_persisted(
    generator,
    student,
    records,
    db_session,
):
    generator.generate(student.id, records)

    count = db_session.scalar(
        select(func.count()).select_from(Prediction),
    )

    assert count == 3


def test_prediction_ids_are_unique(
    generator,
    student,
    records,
):
    bundle = generator.generate(student.id, records)

    assert (
        len(
            {
                bundle.academic.id,
                bundle.dropout.id,
                bundle.clustering.id,
            }
        )
        == 3
    )


def test_predictions_reference_student(
    generator,
    student,
    records,
):
    bundle = generator.generate(student.id, records)

    for prediction in (
        bundle.academic,
        bundle.dropout,
        bundle.clustering,
    ):
        assert prediction.student_id == student.id


def test_predictions_store_input_features(
    generator,
    student,
    records,
):
    bundle = generator.generate(student.id, records)

    expected = build_demo_features(records)

    for prediction in (
        bundle.academic,
        bundle.dropout,
        bundle.clustering,
    ):
        assert prediction.input_features == expected


def test_explanation_availability(
    generator,
    student,
    records,
):
    bundle = generator.generate(student.id, records)

    assert bundle.academic.explanation_available is True
    assert bundle.dropout.explanation_available is True
    assert bundle.clustering.explanation_available is False


def test_dashboard_reflects_generated_predictions(
    generator,
    student,
    records,
    db_session,
):
    generator.generate(student.id, records)

    summary = DashboardService(db_session).get_summary()

    assert summary.students.active_students == 1
    assert summary.predictions.total_predictions == 3
    assert summary.predictions.academic_predictions == 1
    assert summary.predictions.dropout_predictions == 1
    assert summary.predictions.clustering_predictions == 1
    assert summary.includes_mock_predictions is True
    assert summary.academic_risk.unassessed == 0
    assert summary.dropout_risk.unassessed == 0


def test_cluster_distribution_reflects_assignment(
    generator,
    student,
    records,
    db_session,
    providers,
):
    bundle = generator.generate(student.id, records)

    service = ClusteringService(
        session=db_session,
        provider=providers.clustering,
    )

    distribution = service.get_distribution()

    assert distribution.total_students == 1

    assigned_cluster = bundle.clustering.result["cluster_id"]

    cluster = next(
        cluster for cluster in distribution.clusters if cluster.cluster_id == assigned_cluster
    )

    assert cluster.student_count == 1


def test_missing_student_is_rejected(
    generator,
    records,
):
    with pytest.raises(NotFoundError) as exc:
        generator.generate(uuid4(), records)

    assert exc.value.code == "STUDENT_NOT_FOUND"


def test_inactive_student_is_rejected(
    generator,
    student,
    records,
    db_session,
):
    student.is_active = False
    db_session.commit()

    with pytest.raises(BadRequestError) as exc:
        generator.generate(student.id, records)

    assert exc.value.code == "STUDENT_INACTIVE"


def test_invalid_records_do_not_create_predictions(
    generator,
    student,
    db_session,
):
    with pytest.raises(ValueError):
        generator.generate(student.id, [])

    count = db_session.scalar(
        select(func.count()).select_from(Prediction),
    )

    assert count == 0


def test_non_mock_provider_is_rejected(
    db_session,
    providers,
):
    metadata = providers.academic.metadata.model_copy(
        update={"is_mock": False},
    )

    with patch.object(
        type(providers.academic),
        "metadata",
        new=metadata,
    ):
        with pytest.raises(
            ValueError,
            match="requires mock providers",
        ):
            DemoPredictionGenerator(
                session=db_session,
                providers=providers,
            )
