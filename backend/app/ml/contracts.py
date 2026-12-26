from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from app.schemas.prediction import (
    AcademicPredictionResult,
    DropoutPredictionResult,
    PredictionExplanation,
)


class ProviderMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=1, max_length=100)
    model_type: Literal["academic", "dropout", "clustering"]
    version: str = Field(min_length=1, max_length=64)
    is_mock: bool


class AcademicInferenceResult(BaseModel):
    result: AcademicPredictionResult
    explanation: PredictionExplanation | None = None


class DropoutInferenceResult(BaseModel):
    result: DropoutPredictionResult
    explanation: PredictionExplanation | None = None


class ClusterAssignment(BaseModel):
    cluster_id: int = Field(ge=0)
    label: str = Field(min_length=1)
    description: str | None = None
    characteristics: dict[str, JsonValue] = Field(
        default_factory=dict,
    )
