from sqlalchemy.orm import Session

from app.core.exceptions import ServiceUnavailableError
from app.ml.registry import ProviderRegistry
from app.repositories.ml_model import MLModelRepository
from app.schemas.prediction import PredictionModelInfo
from app.services.prediction_mapper import build_model_info


class ModelInitializationService:
    def __init__(
        self,
        session: Session,
        providers: ProviderRegistry,
    ) -> None:
        self.session = session
        self.providers = providers
        self.repository = MLModelRepository(session)

    def initialize_models(self) -> list[PredictionModelInfo]:
        providers = (
            self.providers.academic,
            self.providers.dropout,
            self.providers.clustering,
        )

        try:
            models = []

            for provider in providers:
                model = self.repository.get_or_register(
                    provider.metadata,
                )

                if not model.is_active:
                    raise ServiceUnavailableError(
                        code="ML_MODEL_INACTIVE",
                        message=(f"Model {model.name} version {model.version} is inactive."),
                    )

                models.append(
                    build_model_info(model),
                )

            self.session.commit()

            return models

        except Exception:
            self.session.rollback()
            raise
