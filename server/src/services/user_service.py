from uuid import UUID
from sqlalchemy.orm import Session

from src.crud import user as user_crud
from src.models.user import User, RoleEnum
from src.schemas.user_schema import AdminUserCreateSchema
from src.utils.app_error import BadRequestError, ConflictError, NotFoundError
from src.utils.password import hash_password


def ensure_unique_credentials(db: Session, email: str, username: str) -> None:
    if user_crud.find_user_by_email(db, email):
        raise ConflictError("Email already exists")
    if user_crud.find_user_by_username(db, username):
        raise ConflictError("Username already exists")


def create_user_as_admin(db: Session, data: AdminUserCreateSchema) -> User:
    ensure_unique_credentials(db, data.email, data.username)
    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role,
    )
    return user_crud.create_user(db, user)


def get_all_users(db: Session) -> list[User]:
    return user_crud.find_all_users(db)


def update_user_role(db: Session, user_id: UUID, new_role: RoleEnum, current_user: User) -> User:
    user = user_crud.find_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    if user.id == current_user.id:
        raise BadRequestError("You cannot change your own role")

    user.role = new_role
    return user_crud.update_user(db, user)
