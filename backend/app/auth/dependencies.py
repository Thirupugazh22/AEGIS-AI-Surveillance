from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.security import decode_token
from app.core.exceptions import AuthenticationException
from app.repositories.user_repository import UserRepository
from app.models.user import User

# ============================================================
# OAuth2 Scheme
#
# This endpoint is used ONLY by Swagger UI's "Authorize" button.
# React frontend continues using POST /auth/login (JSON).
# ============================================================
reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl="/auth/login/oauth2"
)


# ============================================================
# Get Current Authenticated User
# ============================================================
def get_current_user(
    token: str = Depends(reusable_oauth2),
    db: Session = Depends(get_db)
) -> User:
    """
    Validate JWT access token and return the authenticated user.
    """

    payload = decode_token(token)

    if payload is None:
        raise AuthenticationException("Could not validate credentials")

    if payload.get("type") != "access":
        raise AuthenticationException("Invalid access token")

    user_id = payload.get("sub")

    if user_id is None:
        raise AuthenticationException("Invalid token payload")

    user_repo = UserRepository(db)

    user = user_repo.get_by_id(int(user_id))

    if user is None:
        raise AuthenticationException("User not found")

    return user