import os
from typing import List, Union
from pydantic import AnyHttpUrl, validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Surveillance Backend"
    API_V1_STR: str = ""
    SECRET_KEY: str = "change_this_to_a_secure_secret_key_in_production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    WEAPON_CONFIRMATION_THRESHOLD: float = 0.70
    CASCADE_MOTION_VELOCITY_THRESH: float = 0.015
    CASCADE_MIN_INTERVAL_FRAMES: int = 12
    CASCADE_FALLBACK_INTERVAL_FRAMES: int = 24

    # Second-Stage Incident Confirmation Model (R3D-18)
    SECOND_STAGE_ENABLED: bool = True
    SECOND_STAGE_MODEL_PATH: str = "second_model.pth"
    SECOND_STAGE_WINDOW_FRAMES: int = 16
    SECOND_STAGE_STRIDE_FRAMES: int = 16
    SECOND_STAGE_BATCH_SIZE: int = 4
    SECOND_STAGE_VIOLENCE_THRESH: float = 0.40
    SECOND_STAGE_WEAPONIZED_THRESH: float = 0.40

    # Database
    DATABASE_URL: str = "sqlite:///./surveillance.db"

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"

settings = Settings()
