from uuid import UUID
from sqlalchemy.orm import Session

from src.crud import user as user_crud
from src.models.user import User, RoleEnum
from src.utils.app_error import BadRequestError, NotFoundError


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
