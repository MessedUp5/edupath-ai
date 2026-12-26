from abc import ABC, abstractmethod

from pydantic import JsonValue

from app.ml.contracts import (
    AcademicInferenceResult,
    ClusterAssignment,
    DropoutInferenceResult,
    ProviderMetadata,
)

type FeatureInput = dict[str, JsonValue]


class MLProvider(ABC):
    @property
    @abstractmethod
    def metadata(self) -> ProviderMetadata:
        raise NotImplementedError


class AcademicPredictionProvider(MLProvider):
    @abstractmethod
    def predict(
        self,
        features: FeatureInput,
    ) -> AcademicInferenceResult:
        raise NotImplementedError


class DropoutPredictionProvider(MLProvider):
    @abstractmethod
    def predict(
        self,
        features: FeatureInput,
    ) -> DropoutInferenceResult:
        raise NotImplementedError


class ClusteringProvider(MLProvider):
    @abstractmethod
    def get_clusters(self) -> list[ClusterAssignment]:
        raise NotImplementedError

    @abstractmethod
    def predict(
        self,
        features: FeatureInput,
    ) -> ClusterAssignment:
        raise NotImplementedError
