from uuid import UUID
from sqlalchemy import or_
from sqlalchemy.orm import Session
from src.crud.pagination import LIKE_ESCAPE, contains_pattern, paginate
from src.models.user import User
from src.schemas.pagination_schema import PaginationParams


def find_user_by_id(db: Session, user_id: UUID) -> User | None:
    return db.query(User).filter(User.id == user_id).first()

def find_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()

def find_users_page(db: Session, pagination: PaginationParams, search: str | None = None) -> tuple[list[User], int]:
    query = db.query(User)
    if search:
        pattern = contains_pattern(search)
        query = query.filter(or_(User.username.ilike(pattern, escape=LIKE_ESCAPE), User.email.ilike(pattern, escape=LIKE_ESCAPE)))
    return paginate(query.order_by(User.created_at.desc()), pagination)

def find_user_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()

def create_user(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def update_user(db: Session, user: User) -> User:
    db.commit()
    db.refresh(user)
    return user

def delete_user(db: Session, user: User) -> None:
    db.delete(user)
    db.commit()
