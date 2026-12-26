from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    field_validator,
)

from app.core.json_validation import validate_finite_json
from app.schemas.common import PaginatedResponse

RiskLevel = Literal["low", "medium", "high"]
PredictionType = Literal["academic", "dropout", "clustering"]
Probability = Annotated[float, Field(ge=0, le=1)]


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: UUID
    features: dict[str, JsonValue] = Field(min_length=1)

    @field_validator("features")
    @classmethod
    def validate_features(
        cls,
        features: dict[str, JsonValue],
    ) -> dict[str, JsonValue]:
        validate_finite_json(features)
        return features


class AcademicPredictionResult(BaseModel):
    risk_level: RiskLevel
    predicted_pass_rate: Probability


class DropoutPredictionResult(BaseModel):
    risk_level: RiskLevel
    dropout_probability: Probability
    predicted_class: Literal["dropout", "enrolled", "graduate"]


class FeatureContribution(BaseModel):
    feature: str
    value: JsonValue
    contribution: float = Field(allow_inf_nan=False)


class PredictionExplanation(BaseModel):
    method: Literal["shap", "mock"]
    output_label: str
    output_space: Literal["probability", "log_odds", "raw"]
    base_value: float = Field(allow_inf_nan=False)
    features: list[FeatureContribution]


class PredictionModelInfo(BaseModel):
    id: UUID
    name: str
    model_type: PredictionType
    version: str
    is_mock: bool


class PredictionResponse(BaseModel):
    id: UUID
    student_id: UUID
    model: PredictionModelInfo
    input_features: dict[str, JsonValue]
    result: dict[str, JsonValue]
    explanation_available: bool
    created_at: datetime


class AcademicPredictionResponse(PredictionResponse):
    result: AcademicPredictionResult


class DropoutPredictionResponse(PredictionResponse):
    result: DropoutPredictionResult


class PredictionExplanationResponse(BaseModel):
    prediction_id: UUID
    is_mock: bool
    explanation: PredictionExplanation


class PredictionListResponse(PaginatedResponse[PredictionResponse]):
    pass
