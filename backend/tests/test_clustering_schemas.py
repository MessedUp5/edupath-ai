from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.clustering import (
    ClusterDistributionResponse,
    ClusterSummary,
)
from app.schemas.prediction import PredictionModelInfo


def test_cluster_summary() -> None:
    cluster = ClusterSummary(
        cluster_id=0,
        label="Strong performance",
        student_count=90,
        characteristics={
            "average_grade": 15.5,
            "average_approved_units": 5,
        },
    )

    assert cluster.cluster_id == 0
    assert cluster.student_count == 90
    assert cluster.characteristics["average_grade"] == 15.5


def test_cluster_default_values() -> None:
    cluster = ClusterSummary(
        cluster_id=1,
        label="Moderate performance",
        student_count=0,
    )

    assert cluster.description is None
    assert cluster.characteristics == {}


@pytest.mark.parametrize(
    "values",
    [
        {
            "cluster_id": -1,
            "label": "Invalid",
            "student_count": 10,
        },
        {
            "cluster_id": 0,
            "label": "Invalid",
            "student_count": -1,
        },
    ],
)
def test_invalid_cluster_summary(values: dict) -> None:
    with pytest.raises(ValidationError):
        ClusterSummary(**values)


def test_cluster_distribution_response() -> None:
    response = ClusterDistributionResponse(
        model=PredictionModelInfo(
            id=uuid4(),
            name="Student Clustering Mock",
            model_type="clustering",
            version="0.1.0",
            is_mock=True,
        ),
        total_students=90,
        clusters=[
            ClusterSummary(
                cluster_id=0,
                label="Strong performance",
                student_count=90,
            ),
        ],
        generated_at=datetime.now(UTC),
    )

    assert response.total_students == 90
    assert response.model.is_mock is True
    assert len(response.clusters) == 1


def test_empty_cluster_distribution() -> None:
    response = ClusterDistributionResponse(
        model=PredictionModelInfo(
            id=uuid4(),
            name="Student Clustering Mock",
            model_type="clustering",
            version="0.1.0",
            is_mock=True,
        ),
        total_students=0,
        clusters=[],
        generated_at=datetime.now(UTC),
    )

    assert response.total_students == 0
    assert response.clusters == []
