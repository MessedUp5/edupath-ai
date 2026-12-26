import pytest
from pydantic import ValidationError

from app.ml.contracts import (
    AcademicInferenceResult,
    ClusterAssignment,
    DropoutInferenceResult,
    ProviderMetadata,
)
from app.ml.interfaces import (
    AcademicPredictionProvider,
    ClusteringProvider,
    DropoutPredictionProvider,
    MLProvider,
)


def test_provider_metadata() -> None:
    metadata = ProviderMetadata(
        name="Academic Performance Mock",
        model_type="academic",
        version="0.1.0",
        is_mock=True,
    )

    assert metadata.name == "Academic Performance Mock"
    assert metadata.model_type == "academic"
    assert metadata.version == "0.1.0"
    assert metadata.is_mock is True


def test_provider_metadata_immutable() -> None:
    metadata = ProviderMetadata(
        name="Academic Performance Mock",
        model_type="academic",
        version="0.1.0",
        is_mock=True,
    )

    with pytest.raises(ValidationError):
        metadata.is_mock = False


def test_invalid_provider_type() -> None:
    with pytest.raises(ValidationError):
        ProviderMetadata(
            name="Invalid Provider",
            model_type="unknown",
            version="0.1.0",
            is_mock=True,
        )


def test_academic_inference_result() -> None:
    result = AcademicInferenceResult(
        result={
            "risk_level": "medium",
            "predicted_pass_rate": 0.65,
        },
    )

    assert result.result.risk_level == "medium"
    assert result.result.predicted_pass_rate == 0.65
    assert result.explanation is None


def test_dropout_inference_result() -> None:
    result = DropoutInferenceResult(
        result={
            "risk_level": "high",
            "dropout_probability": 0.82,
            "predicted_class": "dropout",
        },
    )

    assert result.result.risk_level == "high"
    assert result.result.dropout_probability == 0.82
    assert result.result.predicted_class == "dropout"


def test_invalid_academic_probability() -> None:
    with pytest.raises(ValidationError):
        AcademicInferenceResult(
            result={
                "risk_level": "low",
                "predicted_pass_rate": 1.5,
            },
        )


def test_invalid_dropout_probability() -> None:
    with pytest.raises(ValidationError):
        DropoutInferenceResult(
            result={
                "risk_level": "low",
                "dropout_probability": -0.1,
                "predicted_class": "graduate",
            },
        )


def test_cluster_assignment() -> None:
    assignment = ClusterAssignment(
        cluster_id=0,
        label="High Academic Engagement",
        characteristics={"average_grade": 15.5},
    )

    assert assignment.cluster_id == 0
    assert assignment.label == "High Academic Engagement"
    assert assignment.characteristics["average_grade"] == 15.5


def test_invalid_cluster_id() -> None:
    with pytest.raises(ValidationError):
        ClusterAssignment(
            cluster_id=-1,
            label="Invalid Cluster",
        )


@pytest.mark.parametrize(
    "provider_class",
    [
        MLProvider,
        AcademicPredictionProvider,
        DropoutPredictionProvider,
        ClusteringProvider,
    ],
)
def test_abstract_provider_cannot_be_instantiated(
    provider_class,
) -> None:
    with pytest.raises(TypeError):
        provider_class()
