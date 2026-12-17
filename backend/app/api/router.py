from fastapi import APIRouter
from app.api.v1 import auth, health, detection, session

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(auth.router, prefix="", tags=["authentication_aliases"])
api_router.include_router(health.router, prefix="", tags=["health"])
api_router.include_router(detection.router, prefix="/detection", tags=["detection"])
api_router.include_router(session.router, prefix="/session", tags=["session"])
api_router.include_router(session.router, prefix="/api/v1/session", tags=["session_v1"])
