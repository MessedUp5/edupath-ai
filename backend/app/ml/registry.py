from dataclasses import dataclass
from functools import lru_cache

from app.core.config import Settings, get_settings
from app.core.exceptions import ServiceUnavailableError
from app.ml.interfaces import (
    AcademicPredictionProvider,
    ClusteringProvider,
    DropoutPredictionProvider,
)
from app.ml.providers.mock_academic import MockAcademicProvider
from app.ml.providers.mock_clustering import MockClusteringProvider
from app.ml.providers.mock_dropout import MockDropoutProvider


@dataclass(frozen=True, slots=True)
class ProviderRegistry:
    academic: AcademicPredictionProvider
    dropout: DropoutPredictionProvider
    clustering: ClusteringProvider

    @property
    def includes_mock_providers(self) -> bool:
        return any(
            provider.metadata.is_mock
            for provider in (
                self.academic,
                self.dropout,
                self.clustering,
            )
        )


def create_provider_registry(
    settings: Settings,
) -> ProviderRegistry:
    if settings.ml_provider == "real":
        raise ServiceUnavailableError(
            code="ML_PROVIDER_UNAVAILABLE",
            message="Real ML providers are not yet available.",
        )

    if settings.environment == "production":
        raise ServiceUnavailableError(
            code="MOCK_PROVIDER_DISABLED",
            message="Mock ML providers are disabled in production.",
        )

    return ProviderRegistry(
        academic=MockAcademicProvider(),
        dropout=MockDropoutProvider(),
        clustering=MockClusteringProvider(),
    )


@lru_cache
def get_provider_registry() -> ProviderRegistry:
    return create_provider_registry(get_settings())
