from fastapi import APIRouter

from app.api.v1 import (
    academic_records,
    clustering,
    dashboard,
    health,
    predictions,
    readiness,
    students,
)

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(readiness.router)
api_router.include_router(students.router)
api_router.include_router(academic_records.router)

api_router.include_router(predictions.router)
api_router.include_router(dashboard.router)
api_router.include_router(clustering.router)
