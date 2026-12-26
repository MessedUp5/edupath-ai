from app.ml.contracts import (
    ClusterAssignment,
    ProviderMetadata,
)
from app.ml.interfaces import (
    ClusteringProvider,
    FeatureInput,
)
from app.ml.providers.mock_utils import deterministic_score


class MockClusteringProvider(ClusteringProvider):
    _metadata = ProviderMetadata(
        name="Student Clustering Mock",
        model_type="clustering",
        version="0.1.0",
        is_mock=True,
    )

    @property
    def metadata(self) -> ProviderMetadata:
        return self._metadata

    def get_clusters(self) -> list[ClusterAssignment]:
        return [
            ClusterAssignment(
                cluster_id=0,
                label="High Academic Engagement",
                description=("Simulated group with stronger academic engagement."),
                characteristics={
                    "engagement_level": "high",
                },
            ),
            ClusterAssignment(
                cluster_id=1,
                label="Moderate Academic Engagement",
                description=("Simulated group with moderate academic engagement."),
                characteristics={
                    "engagement_level": "moderate",
                },
            ),
            ClusterAssignment(
                cluster_id=2,
                label="Academic Support Required",
                description=("Simulated group representing students who may require support."),
                characteristics={
                    "engagement_level": "low",
                },
            ),
        ]

    def predict(
        self,
        features: FeatureInput,
    ) -> ClusterAssignment:
        clusters = self.get_clusters()

        score = deterministic_score(
            features,
            namespace="clustering-v0.1.0",
        )

        cluster_index = min(
            int(score * len(clusters)),
            len(clusters) - 1,
        )

        return clusters[cluster_index]
