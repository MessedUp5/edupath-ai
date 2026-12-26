from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.api.dependencies import ClusteringServiceDependency
from app.schemas.clustering import ClusterDistributionResponse
from app.schemas.common import ErrorResponse, PaginationParams
from app.schemas.student import StudentListResponse

router = APIRouter(
    prefix="/clusters",
    tags=["Clustering"],
    responses={
        500: {
            "model": ErrorResponse,
            "description": "Internal server error",
        },
        503: {
            "model": ErrorResponse,
            "description": "Clustering model unavailable",
        },
    },
)


@router.get(
    "",
    response_model=ClusterDistributionResponse,
    summary="Retrieve student cluster distribution",
    description=(
        "Returns cluster definitions and student counts "
        "for the currently configured clustering model. "
        "Only the latest assignment of each active student "
        "is included."
    ),
)
def get_cluster_distribution(
    service: ClusteringServiceDependency,
) -> ClusterDistributionResponse:
    return service.get_distribution()


@router.get(
    "/{cluster_id}/students",
    response_model=StudentListResponse,
    summary="Retrieve students belonging to a cluster",
    description=(
        "Returns paginated active students assigned to "
        "the requested cluster in the current model version."
    ),
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Cluster not found",
        },
        422: {
            "model": ErrorResponse,
            "description": "Request validation failed",
        },
    },
)
def list_cluster_students(
    cluster_id: Annotated[int, Path(ge=0)],
    service: ClusteringServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> StudentListResponse:
    return service.list_students(
        cluster_id=cluster_id,
        pagination=PaginationParams(
            page=page,
            page_size=page_size,
        ),
    )
