from app.ml.contracts import (
    AcademicInferenceResult,
    ProviderMetadata,
)
from app.ml.interfaces import (
    AcademicPredictionProvider,
    FeatureInput,
)
from app.ml.providers.mock_explanation import build_mock_explanation
from app.ml.providers.mock_utils import (
    academic_risk_level,
    deterministic_score,
)
from app.schemas.prediction import AcademicPredictionResult


class MockAcademicProvider(AcademicPredictionProvider):
    _metadata = ProviderMetadata(
        name="Academic Performance Mock",
        model_type="academic",
        version="0.1.0",
        is_mock=True,
    )

    @property
    def metadata(self) -> ProviderMetadata:
        return self._metadata

    def predict(
        self,
        features: FeatureInput,
    ) -> AcademicInferenceResult:
        score = deterministic_score(
            features,
            namespace="academic-v0.1.0",
        )

        predicted_pass_rate = round(
            0.10 + (score * 0.85),
            4,
        )

        result = AcademicPredictionResult(
            risk_level=academic_risk_level(
                predicted_pass_rate,
            ),
            predicted_pass_rate=predicted_pass_rate,
        )

        return AcademicInferenceResult(
            result=result,
            explanation=build_mock_explanation(
                features=features,
                prediction=predicted_pass_rate,
                output_label="predicted_pass_rate",
            ),
        )
