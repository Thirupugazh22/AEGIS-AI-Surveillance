from sqlalchemy.orm import Session
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate
from app.core.security import get_password_hash
from app.models.user import User

class UserService:
    def __init__(self, db: Session):
        self.user_repo = UserRepository(db)

    def seed_default_admin(self) -> User:
        admin_username = "admin"
        existing = self.user_repo.get_by_username(admin_username)
        if existing:
            return existing

        admin_create = UserCreate(
            username="admin",
            email="admin@surveillance.com",
            password="adminpassword123",
            role="admin"
        )
        hashed_password = get_password_hash(admin_create.password)
        return self.user_repo.create(admin_create, hashed_password)
