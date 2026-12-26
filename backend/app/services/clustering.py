from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import (
    NotFoundError,
    ServiceUnavailableError,
)
from app.ml.contracts import ClusterAssignment
from app.ml.interfaces import ClusteringProvider
from app.models.ml_model import MLModel
from app.repositories.clustering import ClusteringRepository
from app.repositories.ml_model import MLModelRepository
from app.schemas.clustering import (
    ClusterDistributionResponse,
    ClusterSummary,
)
from app.schemas.common import PaginationMeta, PaginationParams
from app.schemas.student import (
    StudentListResponse,
    StudentResponse,
)
from app.services.prediction_mapper import build_model_info


class ClusteringService:
    def __init__(
        self,
        session: Session,
        provider: ClusteringProvider,
    ) -> None:
        self.provider = provider
        self.models = MLModelRepository(session)
        self.repository = ClusteringRepository(session)

    def _get_model(self) -> MLModel:
        metadata = self.provider.metadata

        model = self.models.get_by_name_and_version(
            metadata.name,
            metadata.version,
        )

        if model is None:
            raise ServiceUnavailableError(
                code="CLUSTERING_MODEL_NOT_REGISTERED",
                message="The clustering model has not been registered.",
            )

        if model.model_type != "clustering" or model.is_mock != metadata.is_mock:
            raise ServiceUnavailableError(
                code="CLUSTERING_MODEL_METADATA_MISMATCH",
                message="The registered clustering model is incompatible.",
            )

        if not model.is_active:
            raise ServiceUnavailableError(
                code="ML_MODEL_INACTIVE",
                message="The requested ML model is inactive.",
            )

        return model

    def _get_cluster_definitions(
        self,
    ) -> dict[int, ClusterAssignment]:
        definitions = {}

        for cluster in self.provider.get_clusters():
            if cluster.cluster_id in definitions:
                raise ServiceUnavailableError(
                    code="INVALID_CLUSTER_DEFINITIONS",
                    message="The clustering model contains duplicate cluster IDs.",
                )

            definitions[cluster.cluster_id] = cluster

        if not definitions:
            raise ServiceUnavailableError(
                code="INVALID_CLUSTER_DEFINITIONS",
                message="The clustering model has no cluster definitions.",
            )

        return definitions

    def get_distribution(
        self,
    ) -> ClusterDistributionResponse:
        model = self._get_model()
        definitions = self._get_cluster_definitions()

        counts = self.repository.get_cluster_counts(
            model.id,
        )

        clusters = [
            ClusterSummary(
                cluster_id=cluster.cluster_id,
                label=cluster.label,
                description=cluster.description,
                characteristics=cluster.characteristics,
                student_count=counts.get(
                    cluster.cluster_id,
                    0,
                ),
            )
            for cluster in sorted(
                definitions.values(),
                key=lambda item: item.cluster_id,
            )
        ]

        return ClusterDistributionResponse(
            model=build_model_info(model),
            total_students=sum(cluster.student_count for cluster in clusters),
            clusters=clusters,
            generated_at=datetime.now(UTC),
        )

    def list_students(
        self,
        cluster_id: int,
        pagination: PaginationParams,
    ) -> StudentListResponse:
        model = self._get_model()
        definitions = self._get_cluster_definitions()

        if cluster_id not in definitions:
            raise NotFoundError(
                code="CLUSTER_NOT_FOUND",
                message="The requested cluster was not found.",
            )

        students = self.repository.list_cluster_students(
            model_id=model.id,
            cluster_id=cluster_id,
            offset=pagination.offset,
            limit=pagination.page_size,
        )

        total = self.repository.count_cluster_students(
            model_id=model.id,
            cluster_id=cluster_id,
        )

        return StudentListResponse(
            items=[StudentResponse.model_validate(student) for student in students],
            pagination=PaginationMeta.from_total(
                pagination,
                total,
            ),
        )
