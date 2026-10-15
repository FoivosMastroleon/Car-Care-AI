from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from src.crud import user as user_crud
from src.crud import auth_session as auth_session_crud
from src.models.user import User, RoleEnum
from src.schemas.pagination_schema import PaginationParams, build_page
from src.schemas.user_schema import AdminUserCreateSchema, PasswordChangeSchema, ProfileUpdateSchema
from src.utils.app_error import BadRequestError, ConflictError, NotFoundError
from src.utils.password import hash_password, verify_password


def ensure_unique_credentials(db: Session, email: str, username: str | None) -> None:
    if user_crud.find_user_by_email(db, email):
        raise ConflictError("Email already exists")
    if username and user_crud.find_user_by_username(db, username):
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


def update_own_profile(db: Session, data: ProfileUpdateSchema, current_user: User) -> User:
    username = data.username
    if username and username != current_user.username and user_crud.find_user_by_username(db, username):
        raise ConflictError("Username already exists")

    current_user.username = username
    return user_crud.update_user(db, current_user)


def change_own_password(db: Session, data: PasswordChangeSchema, current_user: User, current_session_id: UUID) -> None:
    if not verify_password(data.current_password, current_user.password_hash):
        raise BadRequestError("Current password is incorrect")
    if data.new_password == data.current_password:
        raise BadRequestError("The new password must be different from the current one")

    current_user.password_hash = hash_password(data.new_password)
    user_crud.update_user(db, current_user)
    # Whoever knew the old password is logged out everywhere except here.
    auth_session_crud.revoke_user_sessions(db, current_user.id, datetime.now(timezone.utc), except_session_id=current_session_id)


def get_users_page(db: Session, pagination: PaginationParams, search: str | None = None) -> dict:
    users, total = user_crud.find_users_page(db, pagination, search)
    return build_page(users, total, pagination)


def update_user_role(db: Session, user_id: UUID, new_role: RoleEnum, current_user: User) -> User:
    user = user_crud.find_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    if user.id == current_user.id:
        raise BadRequestError("You cannot change your own role")

    user.role = new_role
    return user_crud.update_user(db, user)
