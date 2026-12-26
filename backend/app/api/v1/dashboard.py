from fastapi import APIRouter

from app.api.dependencies import DashboardServiceDependency
from app.schemas.common import ErrorResponse
from app.schemas.dashboard import DashboardSummaryResponse

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    responses={
        500: {
            "model": ErrorResponse,
            "description": "Internal server error",
        },
    },
)


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
    summary="Retrieve dashboard statistics",
    description=(
        "Returns student statistics, historical prediction counts, "
        "latest academic and dropout risk distributions, "
        "recent predictions, and mock prediction status."
    ),
)
def get_dashboard_summary(
    service: DashboardServiceDependency,
) -> DashboardSummaryResponse:
    return service.get_summary()
