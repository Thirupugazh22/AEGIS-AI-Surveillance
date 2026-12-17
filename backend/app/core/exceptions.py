from fastapi import Request, status
from fastapi.responses import JSONResponse
from app.core.logging import logger

class BaseAppException(Exception):
    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class AuthenticationException(BaseAppException):
    def __init__(self, message: str = "Invalid credentials"):
        super().__init__(message=message, status_code=status.HTTP_401_UNAUTHORIZED)

class PermissionDeniedException(BaseAppException):
    def __init__(self, message: str = "Permission denied"):
        super().__init__(message=message, status_code=status.HTTP_403_FORBIDDEN)

class UserNotFoundException(BaseAppException):
    def __init__(self, message: str = "User not found"):
        super().__init__(message=message, status_code=status.HTTP_404_NOT_FOUND)

class UserAlreadyExistsException(BaseAppException):
    def __init__(self, message: str = "User already exists"):
        super().__init__(message=message, status_code=status.HTTP_409_CONFLICT)

async def app_exception_handler(request: Request, exc: BaseAppException):
    logger.error(f"Application error on {request.url.path}: {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message}
    )

async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled server error on {request.url.path}: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"}
    )
