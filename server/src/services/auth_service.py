from uuid import UUID
from sqlalchemy.orm import Session

from src.crud import user as user_crud
from src.models.user import User
from src.schemas.user_schema import UserCreateSchema, UserLoginSchema
from src.utils.password import hash_password, verify_password
from src.utils.jwt_utils import create_access_token
from src.utils.app_error import ConflictError, UnauthorizedError


def register(db: Session, data: UserCreateSchema) -> tuple[User, str]:
    existing_user = user_crud.find_user_by_email(db, data.email)
    if existing_user:
        raise ConflictError("Email already exists")

    if user_crud.find_user_by_username(db, data.username):
        raise ConflictError("Username already exists")

    hashed_password = hash_password(data.password)
    new_user = User(
        username=data.username,
        email=data.email,
        password_hash=hashed_password
    )
    created_user = user_crud.create_user(db, new_user)
    token = create_access_token({"sub": str(created_user.id), "role": created_user.role.value})
    return created_user, token


def login(db: Session, data: UserLoginSchema) -> tuple[User, str]:
    user = user_crud.find_user_by_email(db, data.email)
    if not user or not verify_password(data.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")

    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    return user, token


def get_me(db: Session, user_id: UUID) -> User:
    user = user_crud.find_user_by_id(db, user_id)
    if not user:
        raise UnauthorizedError("User not found")
    return user