from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.demo.features import build_demo_features
from app.ml.registry import ProviderRegistry
from app.schemas.academic_record import AcademicRecordCreate
from app.schemas.prediction import (
    AcademicPredictionResponse,
    DropoutPredictionResponse,
    PredictionRequest,
    PredictionResponse,
)
from app.services.prediction import PredictionService


@dataclass(frozen=True, slots=True)
class DemoPredictionBundle:
    academic: AcademicPredictionResponse
    dropout: DropoutPredictionResponse
    clustering: PredictionResponse


class DemoPredictionGenerator:
    def __init__(
        self,
        session: Session,
        providers: ProviderRegistry,
    ) -> None:
        configured_providers = (
            providers.academic,
            providers.dropout,
            providers.clustering,
        )

        if not all(provider.metadata.is_mock for provider in configured_providers):
            raise ValueError("Demo prediction generation requires mock providers.")

        self.service = PredictionService(
            session=session,
            providers=providers,
        )

    def generate(
        self,
        student_id: UUID,
        records: list[AcademicRecordCreate],
    ) -> DemoPredictionBundle:
        features = build_demo_features(records)

        request = PredictionRequest(
            student_id=student_id,
            features=features,
        )

        academic = self.service.predict_academic(request)
        dropout = self.service.predict_dropout(request)
        clustering = self.service.predict_clustering(request)

        return DemoPredictionBundle(
            academic=academic,
            dropout=dropout,
            clustering=clustering,
        )
