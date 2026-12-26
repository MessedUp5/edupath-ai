from typing import Literal

from app.ml.contracts import (
    DropoutInferenceResult,
    ProviderMetadata,
)
from app.ml.interfaces import (
    DropoutPredictionProvider,
    FeatureInput,
)
from app.ml.providers.mock_explanation import build_mock_explanation
from app.ml.providers.mock_utils import (
    deterministic_score,
    dropout_risk_level,
)
from app.schemas.prediction import DropoutPredictionResult

type OutcomeClass = Literal["dropout", "enrolled", "graduate"]


class MockDropoutProvider(DropoutPredictionProvider):
    _metadata = ProviderMetadata(
        name="Dropout Risk Mock",
        model_type="dropout",
        version="0.1.0",
        is_mock=True,
    )

    @property
    def metadata(self) -> ProviderMetadata:
        return self._metadata

    def predict_probabilities(
        self,
        features: FeatureInput,
    ) -> dict[OutcomeClass, float]:
        dropout_score = deterministic_score(
            features,
            namespace="dropout-v0.1.0",
        )

        dropout_probability = round(
            0.05 + (dropout_score * 0.90),
            4,
        )

        remaining_probability = 1.0 - dropout_probability

        enrolled_score = deterministic_score(
            features,
            namespace="enrolled-v0.1.0",
        )

        enrolled_probability = remaining_probability * enrolled_score

        graduate_probability = remaining_probability - enrolled_probability

        return {
            "dropout": dropout_probability,
            "enrolled": enrolled_probability,
            "graduate": graduate_probability,
        }

    def predict(
        self,
        features: FeatureInput,
    ) -> DropoutInferenceResult:
        probabilities = self.predict_probabilities(features)

        predicted_class = max(
            probabilities,
            key=probabilities.__getitem__,
        )

        dropout_probability = probabilities["dropout"]

        result = DropoutPredictionResult(
            risk_level=dropout_risk_level(
                dropout_probability,
            ),
            dropout_probability=dropout_probability,
            predicted_class=predicted_class,
        )

        return DropoutInferenceResult(
            result=result,
            explanation=build_mock_explanation(
                features=features,
                prediction=dropout_probability,
                output_label="dropout_probability",
            ),
        )
