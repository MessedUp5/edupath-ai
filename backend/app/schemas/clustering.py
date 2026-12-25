from datetime import datetime

from pydantic import BaseModel, Field, JsonValue

from app.schemas.prediction import PredictionModelInfo


class ClusterSummary(BaseModel):
    cluster_id: int = Field(ge=0)
    label: str
    description: str | None = None
    student_count: int = Field(ge=0)
    characteristics: dict[str, JsonValue] = Field(
        default_factory=dict,
    )


class ClusterDistributionResponse(BaseModel):
    model: PredictionModelInfo
    total_students: int = Field(ge=0)
    clusters: list[ClusterSummary]
    generated_at: datetime
