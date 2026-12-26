from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.ml.registry import ProviderRegistry, get_provider_registry
from app.services.academic_record import AcademicRecordService
from app.services.clustering import ClusteringService
from app.services.dashboard import DashboardService
from app.services.prediction import PredictionService
from app.services.prediction_query import PredictionQueryService
from app.services.student import StudentService

DatabaseSession = Annotated[Session, Depends(get_db)]


def get_student_service(
    session: DatabaseSession,
) -> StudentService:
    return StudentService(session)


StudentServiceDependency = Annotated[
    StudentService,
    Depends(get_student_service),
]


def get_academic_record_service(
    session: DatabaseSession,
) -> AcademicRecordService:
    return AcademicRecordService(session)


AcademicRecordServiceDependency = Annotated[
    AcademicRecordService,
    Depends(get_academic_record_service),
]


ProviderRegistryDependency = Annotated[
    ProviderRegistry,
    Depends(get_provider_registry),
]


def get_prediction_service(
    session: DatabaseSession,
    providers: ProviderRegistryDependency,
) -> PredictionService:
    return PredictionService(
        session=session,
        providers=providers,
    )


PredictionServiceDependency = Annotated[
    PredictionService,
    Depends(get_prediction_service),
]


def get_prediction_query_service(
    session: DatabaseSession,
) -> PredictionQueryService:
    return PredictionQueryService(session)


PredictionQueryServiceDependency = Annotated[
    PredictionQueryService,
    Depends(get_prediction_query_service),
]


def get_dashboard_service(
    session: DatabaseSession,
) -> DashboardService:
    return DashboardService(session)


DashboardServiceDependency = Annotated[
    DashboardService,
    Depends(get_dashboard_service),
]


def get_clustering_service(
    session: DatabaseSession,
    providers: ProviderRegistryDependency,
) -> ClusteringService:
    return ClusteringService(
        session=session,
        provider=providers.clustering,
    )


ClusteringServiceDependency = Annotated[
    ClusteringService,
    Depends(get_clustering_service),
]
