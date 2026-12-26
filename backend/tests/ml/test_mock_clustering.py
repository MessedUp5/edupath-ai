from copy import deepcopy

import pytest

from app.ml.contracts import ClusterAssignment
from app.ml.interfaces import ClusteringProvider
from app.ml.providers.mock_clustering import MockClusteringProvider


def test_provider_interface() -> None:
    assert isinstance(
        MockClusteringProvider(),
        ClusteringProvider,
    )


def test_provider_metadata() -> None:
    metadata = MockClusteringProvider().metadata

    assert metadata.name == "Student Clustering Mock"
    assert metadata.model_type == "clustering"
    assert metadata.version == "0.1.0"
    assert metadata.is_mock is True


def test_cluster_catalogue() -> None:
    clusters = MockClusteringProvider().get_clusters()

    assert len(clusters) == 3

    assert {cluster.cluster_id for cluster in clusters} == {0, 1, 2}


def test_cluster_labels_are_unique() -> None:
    clusters = MockClusteringProvider().get_clusters()

    labels = [cluster.label for cluster in clusters]

    assert len(labels) == len(set(labels))


def test_cluster_assignment() -> None:
    assignment = MockClusteringProvider().predict(
        {"grade": 12.5, "approved": 4},
    )

    assert isinstance(assignment, ClusterAssignment)
    assert assignment.cluster_id in {0, 1, 2}
    assert assignment.label
    assert assignment.description is not None


def test_assignment_is_deterministic() -> None:
    provider = MockClusteringProvider()
    features = {"grade": 12.5}

    assert provider.predict(features) == provider.predict(features)


def test_assignment_independent_of_key_order() -> None:
    provider = MockClusteringProvider()

    first = provider.predict(
        {"grade": 12.5, "approved": 4},
    )

    second = provider.predict(
        {"approved": 4, "grade": 12.5},
    )

    assert first == second


def test_assignment_consistent_across_instances() -> None:
    features = {"grade": 12.5}

    assert MockClusteringProvider().predict(features) == MockClusteringProvider().predict(features)


def test_assignment_does_not_mutate_features() -> None:
    provider = MockClusteringProvider()

    features = {
        "grade": 12.5,
        "nested": {"values": [1, 2, 3]},
    }

    original = deepcopy(features)

    provider.predict(features)

    assert features == original


def test_assignment_without_finalized_features() -> None:
    assignment = MockClusteringProvider().predict(
        {"temporary_feature": "example"},
    )

    assert assignment.cluster_id in {0, 1, 2}


def test_empty_feature_assignment() -> None:
    assignment = MockClusteringProvider().predict({})

    assert assignment.cluster_id in {0, 1, 2}


def test_all_clusters_are_represented() -> None:
    provider = MockClusteringProvider()

    assigned_clusters = {provider.predict({"value": value}).cluster_id for value in range(200)}

    assert assigned_clusters == {0, 1, 2}


def test_assignment_matches_catalogue() -> None:
    provider = MockClusteringProvider()

    catalogue = {cluster.cluster_id: cluster for cluster in provider.get_clusters()}

    for value in range(100):
        assignment = provider.predict({"value": value})

        assert assignment == catalogue[assignment.cluster_id]


def test_catalogue_mutation_does_not_affect_provider() -> None:
    provider = MockClusteringProvider()

    clusters = provider.get_clusters()
    clusters[0].label = "Modified"
    clusters[0].characteristics["engagement_level"] = "modified"

    fresh_clusters = provider.get_clusters()

    assert fresh_clusters[0].label == "High Academic Engagement"
    assert fresh_clusters[0].characteristics["engagement_level"] == "high"


def test_assignment_mutation_does_not_affect_provider() -> None:
    provider = MockClusteringProvider()
    features = {"grade": 12.5}

    original = provider.predict(features)
    modified = provider.predict(features)

    modified.label = "Modified"
    modified.characteristics.clear()

    assert provider.predict(features) == original


@pytest.mark.parametrize(
    ("score", "expected_cluster"),
    [
        (0.0, 0),
        (0.32, 0),
        (0.34, 1),
        (0.66, 1),
        (0.67, 2),
        (1.0, 2),
    ],
)
def test_cluster_assignment_boundaries(
    monkeypatch,
    score: float,
    expected_cluster: int,
) -> None:
    monkeypatch.setattr(
        "app.ml.providers.mock_clustering.deterministic_score",
        lambda features, namespace: score,
    )

    assignment = MockClusteringProvider().predict(
        {"grade": 12.5},
    )

    assert assignment.cluster_id == expected_cluster
