from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.token import Token, LoginRequest, RefreshRequest
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService
from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter()


# ============================================================
# React Frontend Login (JSON)
# ============================================================
@router.post(
    "/login",
    response_model=Token,
    summary="Login (JSON)"
)
async def login_json(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Login endpoint for React frontend.

    Content-Type:
        application/json

    Example:
    {
        "username": "admin",
        "password": "adminpassword123"
    }
    """

    auth_service = AuthService(db)

    return auth_service.authenticate_user(
        login_data.username,
        login_data.password
    )


# ============================================================
# Swagger OAuth2 Login (Form)
# ============================================================
@router.post(
    "/login/oauth2",
    response_model=Token,
    summary="Login (OAuth2 Form)"
)
async def login_oauth2(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    OAuth2 Password Flow login.

    Used only by Swagger UI Authorize button.
    """

    auth_service = AuthService(db)

    return auth_service.authenticate_user(
        form_data.username,
        form_data.password
    )


# ============================================================
# Refresh Token
# ============================================================
@router.post(
    "/refresh",
    response_model=Token,
    summary="Refresh Access Token"
)
async def refresh(
    request_data: RefreshRequest,
    db: Session = Depends(get_db)
):
    """
    Generate a new access token using a valid refresh token.
    """

    auth_service = AuthService(db)

    return auth_service.refresh_access_token(
        request_data.refresh_token
    )


# ============================================================
# Current Logged-in User
# ============================================================
@router.get(
    "/me",
    response_model=UserResponse,
    summary="Current User"
)
async def get_me(
    current_user: User = Depends(get_current_user)
):
    """
    Returns the authenticated user's profile.
    """

    return current_user