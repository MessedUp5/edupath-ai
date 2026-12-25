from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import AcademicRecordServiceDependency
from app.schemas.academic_record import (
    AcademicRecordCreate,
    AcademicRecordResponse,
    AcademicRecordUpdate,
)
from app.schemas.common import ErrorResponse

router = APIRouter(
    tags=["Academic Records"],
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Student or academic record not found",
        },
        422: {
            "model": ErrorResponse,
            "description": "Request validation failed",
        },
        500: {
            "model": ErrorResponse,
            "description": "Internal server error",
        },
    },
)


@router.get(
    "/students/{student_id}/academic-records",
    response_model=list[AcademicRecordResponse],
)
def list_academic_records(
    student_id: UUID,
    service: AcademicRecordServiceDependency,
) -> list[AcademicRecordResponse]:
    return service.list_records(student_id)


@router.post(
    "/students/{student_id}/academic-records",
    response_model=AcademicRecordResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {
            "model": ErrorResponse,
            "description": "Academic record already exists for this period",
        },
    },
)
def create_academic_record(
    student_id: UUID,
    data: AcademicRecordCreate,
    service: AcademicRecordServiceDependency,
) -> AcademicRecordResponse:
    return service.create_record(
        student_id,
        data,
    )


@router.patch(
    "/academic-records/{record_id}",
    response_model=AcademicRecordResponse,
    responses={
        409: {
            "model": ErrorResponse,
            "description": "Academic record already exists for this period",
        },
    },
)
def update_academic_record(
    record_id: UUID,
    data: AcademicRecordUpdate,
    service: AcademicRecordServiceDependency,
) -> AcademicRecordResponse:
    return service.update_record(
        record_id,
        data,
    )
