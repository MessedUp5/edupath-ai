from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.ml.registry import ProviderRegistry, get_provider_registry
from app.services.academic_record import AcademicRecordService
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
