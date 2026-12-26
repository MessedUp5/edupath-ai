from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import PredictionQueryServiceDependency, StudentServiceDependency
from app.schemas.common import ErrorResponse, PaginationParams
from app.schemas.prediction import PredictionListResponse, PredictionType
from app.schemas.student import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentUpdate,
)

router = APIRouter(
    prefix="/students",
    tags=["Students"],
    responses={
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
    "",
    response_model=StudentListResponse,
)
def list_students(
    service: StudentServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    is_active: Annotated[bool | None, Query()] = None,
) -> StudentListResponse:
    pagination = PaginationParams(
        page=page,
        page_size=page_size,
    )

    return service.list_students(
        pagination=pagination,
        is_active=is_active,
    )


@router.post(
    "",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {
            "model": ErrorResponse,
            "description": "Student code already exists",
        },
    },
)
def create_student(
    data: StudentCreate,
    service: StudentServiceDependency,
) -> StudentResponse:
    return service.create_student(data)


@router.get(
    "/{student_id}",
    response_model=StudentResponse,
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Student not found",
        },
    },
)
def get_student(
    student_id: UUID,
    service: StudentServiceDependency,
) -> StudentResponse:
    return service.get_student(student_id)


@router.patch(
    "/{student_id}",
    response_model=StudentResponse,
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Student not found",
        },
        409: {
            "model": ErrorResponse,
            "description": "Student code already exists",
        },
    },
)
def update_student(
    student_id: UUID,
    data: StudentUpdate,
    service: StudentServiceDependency,
) -> StudentResponse:
    return service.update_student(
        student_id,
        data,
    )


@router.delete(
    "/{student_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Student not found",
        },
    },
)
def deactivate_student(
    student_id: UUID,
    service: StudentServiceDependency,
) -> Response:
    service.deactivate_student(student_id)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )


@router.get(
    "/{student_id}/predictions",
    response_model=PredictionListResponse,
    summary="Retrieve student prediction history",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Student not found",
        },
    },
)
def list_student_predictions(
    student_id: UUID,
    service: PredictionQueryServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    model_type: Annotated[PredictionType | None, Query()] = None,
) -> PredictionListResponse:
    return service.list_student_predictions(
        student_id=student_id,
        pagination=PaginationParams(
            page=page,
            page_size=page_size,
        ),
        model_type=model_type,
    )
