from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.ml.contracts import ProviderMetadata
from app.models.ml_model import MLModel


class MLModelRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(
        self,
        model_id: UUID,
    ) -> MLModel | None:
        return self.session.get(MLModel, model_id)

    def get_by_name_and_version(
        self,
        name: str,
        version: str,
    ) -> MLModel | None:
        statement = select(MLModel).where(
            MLModel.name == name,
            MLModel.version == version,
        )

        return self.session.scalar(statement)

    def list_models(
        self,
        model_type: str | None = None,
        is_active: bool | None = None,
    ) -> list[MLModel]:
        statement = select(MLModel)

        if model_type is not None:
            statement = statement.where(
                MLModel.model_type == model_type,
            )

        if is_active is not None:
            statement = statement.where(
                MLModel.is_active == is_active,
            )

        statement = statement.order_by(
            MLModel.created_at.desc(),
            MLModel.id.desc(),
        )

        return list(
            self.session.scalars(statement).all(),
        )

    def get_or_register(
        self,
        metadata: ProviderMetadata,
    ) -> MLModel:
        statement = (
            insert(MLModel)
            .values(
                name=metadata.name,
                model_type=metadata.model_type,
                version=metadata.version,
                is_mock=metadata.is_mock,
                is_active=True,
            )
            .on_conflict_do_nothing(
                constraint="uq_ml_models_name_version",
            )
        )

        self.session.execute(statement)

        model = self.get_by_name_and_version(
            name=metadata.name,
            version=metadata.version,
        )

        if model is None:
            raise RuntimeError(
                "Unable to retrieve registered ML model.",
            )

        if model.model_type != metadata.model_type or model.is_mock != metadata.is_mock:
            raise RuntimeError(
                "Registered model metadata does not match provider metadata.",
            )

        return model
