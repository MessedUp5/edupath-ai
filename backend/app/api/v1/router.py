from fastapi import APIRouter

from app.api.v1 import health, readiness

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(readiness.router)
