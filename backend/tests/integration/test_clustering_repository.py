from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.ml.contracts import ProviderMetadata
from app.models.student import Student
from app.repositories.clustering import ClusteringRepository
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository


@pytest.fixture
def repository(db_session):
    return ClusteringRepository(db_session)


@pytest.fixture
def model(db_session):
    return create_model(db_session)


def create_model(
    session,
    version="0.1.0",
    is_mock=True,
):
    return MLModelRepository(session).get_or_register(
        ProviderMetadata(
            name="Test Clustering Model",
            model_type="clustering",
            version=version,
            is_mock=is_mock,
        ),
    )


def create_student(session, is_active=True):
    student = Student(
        student_code=f"TEST-{uuid4().hex}",
        is_active=is_active,
    )

    session.add(student)
    session.flush()

    return student


def create_assignment(
    session,
    student,
    model,
    cluster_id=0,
    created_at=None,
):
    prediction = PredictionRepository(session).create(
        student_id=student.id,
        model_id=model.id,
        input_features={"grade": 12.5},
        result={
            "cluster_id": cluster_id,
            "label": f"Cluster {cluster_id}",
            "characteristics": {},
        },
    )

    if created_at is not None:
        prediction.created_at = created_at
        session.flush()

    return prediction


def test_empty_cluster_distribution(repository, model):
    assert repository.get_cluster_counts(model.id) == {}


def test_empty_cluster_membership(repository, model):
    assert (
        repository.list_cluster_students(
            model.id,
            0,
        )
        == []
    )

    assert (
        repository.count_cluster_students(
            model.id,
            0,
        )
        == 0
    )


def test_cluster_distribution(
    repository,
    db_session,
    model,
):
    for cluster_id in (0, 0, 1, 2, 2, 2):
        student = create_student(db_session)

        create_assignment(
            db_session,
            student,
            model,
            cluster_id,
        )

    assert repository.get_cluster_counts(model.id) == {
        0: 2,
        1: 1,
        2: 3,
    }


def test_unassigned_students_excluded(
    repository,
    db_session,
    model,
):
    create_student(db_session)
    assigned = create_student(db_session)

    create_assignment(
        db_session,
        assigned,
        model,
        1,
    )

    assert repository.get_cluster_counts(model.id) == {
        1: 1,
    }


def test_inactive_students_excluded(
    repository,
    db_session,
    model,
):
    active = create_student(db_session)

    inactive = create_student(
        db_session,
        is_active=False,
    )

    for student in (active, inactive):
        create_assignment(
            db_session,
            student,
            model,
            0,
        )

    assert repository.get_cluster_counts(model.id) == {
        0: 1,
    }

    members = repository.list_cluster_students(
        model.id,
        0,
    )

    assert [student.id for student in members] == [
        active.id,
    ]


def test_latest_assignment_only(
    repository,
    db_session,
    model,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    for index in range(3):
        create_assignment(
            db_session,
            student,
            model,
            cluster_id=index,
            created_at=now + timedelta(seconds=index),
        )

    assert repository.get_cluster_counts(model.id) == {
        2: 1,
    }


def test_previous_cluster_membership_removed(
    repository,
    db_session,
    model,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    create_assignment(
        db_session,
        student,
        model,
        0,
        created_at=now - timedelta(days=1),
    )

    create_assignment(
        db_session,
        student,
        model,
        1,
        created_at=now,
    )

    assert (
        repository.count_cluster_students(
            model.id,
            0,
        )
        == 0
    )

    assert (
        repository.list_cluster_students(
            model.id,
            0,
        )
        == []
    )

    assert (
        repository.count_cluster_students(
            model.id,
            1,
        )
        == 1
    )


def test_repeated_same_cluster_assignment(
    repository,
    db_session,
    model,
):
    student = create_student(db_session)

    for _ in range(5):
        create_assignment(
            db_session,
            student,
            model,
            0,
        )

    assert repository.get_cluster_counts(model.id) == {
        0: 1,
    }

    assert (
        repository.count_cluster_students(
            model.id,
            0,
        )
        == 1
    )


def test_model_versions_are_isolated(
    repository,
    db_session,
    model,
):
    student = create_student(db_session)

    new_model = create_model(
        db_session,
        version="0.2.0",
    )

    create_assignment(
        db_session,
        student,
        model,
        0,
    )

    create_assignment(
        db_session,
        student,
        new_model,
        2,
    )

    assert repository.get_cluster_counts(model.id) == {
        0: 1,
    }

    assert repository.get_cluster_counts(new_model.id) == {
        2: 1,
    }

    assert (
        repository.count_cluster_students(
            new_model.id,
            0,
        )
        == 0
    )


def test_assignment_timestamp_tie_breaker(
    repository,
    db_session,
    model,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    first = create_assignment(
        db_session,
        student,
        model,
        0,
        created_at=now,
    )

    second = create_assignment(
        db_session,
        student,
        model,
        1,
        created_at=now,
    )

    expected = max(
        (first, second),
        key=lambda prediction: prediction.id,
    ).result["cluster_id"]

    assert repository.get_cluster_counts(model.id) == {
        expected: 1,
    }


def test_cluster_membership(
    repository,
    db_session,
    model,
):
    first = create_student(db_session)
    second = create_student(db_session)
    third = create_student(db_session)

    create_assignment(db_session, first, model, 0)
    create_assignment(db_session, second, model, 0)
    create_assignment(db_session, third, model, 1)

    members = repository.list_cluster_students(
        model.id,
        0,
    )

    assert {student.id for student in members} == {
        first.id,
        second.id,
    }


def test_cluster_membership_pagination(
    repository,
    db_session,
    model,
):
    for _ in range(5):
        student = create_student(db_session)

        create_assignment(
            db_session,
            student,
            model,
            0,
        )

    first_page = repository.list_cluster_students(
        model.id,
        0,
        offset=0,
        limit=2,
    )

    second_page = repository.list_cluster_students(
        model.id,
        0,
        offset=2,
        limit=2,
    )

    third_page = repository.list_cluster_students(
        model.id,
        0,
        offset=4,
        limit=2,
    )

    assert len(first_page) == 2
    assert len(second_page) == 2
    assert len(third_page) == 1

    all_members = first_page + second_page + third_page

    assert len({student.id for student in all_members}) == 5

    assert (
        repository.count_cluster_students(
            model.id,
            0,
        )
        == 5
    )


def test_cluster_membership_order(
    repository,
    db_session,
    model,
):
    first = create_student(db_session)
    second = create_student(db_session)

    now = datetime.now(UTC)

    first.created_at = now - timedelta(days=1)
    second.created_at = now

    db_session.flush()

    create_assignment(db_session, first, model, 0)
    create_assignment(db_session, second, model, 0)

    members = repository.list_cluster_students(
        model.id,
        0,
    )

    assert [student.id for student in members] == [
        second.id,
        first.id,
    ]


def test_missing_cluster_id_excluded(
    repository,
    db_session,
    model,
):
    student = create_student(db_session)

    prediction = create_assignment(
        db_session,
        student,
        model,
    )

    prediction.result = {
        "label": "Missing cluster ID",
    }

    db_session.flush()

    assert repository.get_cluster_counts(model.id) == {}


@pytest.mark.parametrize(
    "cluster_id",
    [-1, "invalid", 1.5, None, True],
)
def test_invalid_cluster_id_excluded(
    repository,
    db_session,
    model,
    cluster_id,
):
    student = create_student(db_session)

    create_assignment(
        db_session,
        student,
        model,
        cluster_id,
    )

    assert repository.get_cluster_counts(model.id) == {}


def test_invalid_latest_assignment_does_not_use_old(
    repository,
    db_session,
    model,
):
    student = create_student(db_session)
    now = datetime.now(UTC)

    create_assignment(
        db_session,
        student,
        model,
        0,
        created_at=now - timedelta(days=1),
    )

    create_assignment(
        db_session,
        student,
        model,
        "invalid",
        created_at=now,
    )

    assert repository.get_cluster_counts(model.id) == {}

    assert (
        repository.count_cluster_students(
            model.id,
            0,
        )
        == 0
    )


def test_distribution_matches_membership_counts(
    repository,
    db_session,
    model,
):
    for cluster_id in (0, 0, 1, 2, 2):
        student = create_student(db_session)

        create_assignment(
            db_session,
            student,
            model,
            cluster_id,
        )

    counts = repository.get_cluster_counts(model.id)

    for cluster_id, count in counts.items():
        assert (
            repository.count_cluster_students(
                model.id,
                cluster_id,
            )
            == count
        )

        assert (
            len(
                repository.list_cluster_students(
                    model.id,
                    cluster_id,
                ),
            )
            == count
        )

    assert sum(counts.values()) == 5


def test_unknown_model_has_no_assignments(repository):
    model_id = uuid4()

    assert repository.get_cluster_counts(model_id) == {}

    assert (
        repository.list_cluster_students(
            model_id,
            0,
        )
        == []
    )

    assert (
        repository.count_cluster_students(
            model_id,
            0,
        )
        == 0
    )
