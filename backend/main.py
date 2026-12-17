import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.exceptions import BaseAppException, app_exception_handler, global_exception_handler
from app.core.logging import logger
from app.database.base import Base
from app.database.session import engine, SessionLocal
from app.services.user_service import UserService
from app.api.router import api_router

# Import all SQLAlchemy models to register metadata
import app.models.user
import app.models.session

# Create database tables automatically
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AEGIS Surveillance AI Command Center Backend",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception Handlers
app.add_exception_handler(BaseAppException, app_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

# Include Routers
app.include_router(api_router)

# Static Files for Uploads (/uploads)
PROJECT_ROOT = Path(__file__).resolve().parent
UPLOADS_DIR = PROJECT_ROOT / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")


@app.on_event("startup")
def startup_event():
    logger.info("Initializing AEGIS Surveillance Backend...")
    db = SessionLocal()
    try:
        user_service = UserService(db)
        admin = user_service.seed_default_admin()
        logger.info(f"Default admin user initialized: username='{admin.username}', role='{admin.role}'")
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
