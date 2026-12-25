from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.prediction import PredictionResponse


class StudentStatistics(BaseModel):
    total_students: int = Field(ge=0)
    active_students: int = Field(ge=0)
    inactive_students: int = Field(ge=0)


class RiskDistribution(BaseModel):
    low: int = Field(default=0, ge=0)
    medium: int = Field(default=0, ge=0)
    high: int = Field(default=0, ge=0)
    unassessed: int = Field(default=0, ge=0)


class PredictionStatistics(BaseModel):
    total_predictions: int = Field(ge=0)
    academic_predictions: int = Field(ge=0)
    dropout_predictions: int = Field(ge=0)
    clustering_predictions: int = Field(ge=0)


class DashboardSummaryResponse(BaseModel):
    students: StudentStatistics
    predictions: PredictionStatistics
    academic_risk: RiskDistribution
    dropout_risk: RiskDistribution
    recent_predictions: list[PredictionResponse]
    includes_mock_predictions: bool
    generated_at: datetime
