import logging

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.ml.registry import create_provider_registry
from app.services.model_initialization import (
    ModelInitializationService,
)

logger = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    try:
        settings = get_settings()

        if settings.environment != "development":
            logger.error(
                "This command is restricted to development.",
            )
            return 1

        providers = create_provider_registry(settings)

        with SessionLocal() as session:
            service = ModelInitializationService(
                session=session,
                providers=providers,
            )

            models = service.initialize_models()

        logger.info(
            "Initialized %d ML models.",
            len(models),
        )

        for model in models:
            logger.info(
                "%s | type=%s | version=%s | mock=%s | id=%s",
                model.name,
                model.model_type,
                model.version,
                model.is_mock,
                model.id,
            )

        return 0

    except Exception:
        logger.exception(
            "ML model initialization failed.",
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
