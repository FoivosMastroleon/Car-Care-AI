from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user, require_role
from src.schemas.user_schema import (
    UserCreateSchema,
    UserLoginSchema,
    UserSchema,
    TokenSchema,
    ProfileUpdateSchema,
    PasswordChangeSchema,
)
from src.services import auth_service, user_service
from src.models.user import User, RoleEnum


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenSchema)
def register(data: UserCreateSchema, db: Session = Depends(get_db)):
    user, token = auth_service.register(db, data)
    return TokenSchema(access_token=token, token_type="bearer", user=user)


@router.post("/login", response_model=TokenSchema)
def login(data: UserLoginSchema, db: Session = Depends(get_db)):
    user, token = auth_service.login(db, data)
    return TokenSchema(access_token=token, token_type="bearer", user=user)


@router.get("/me", response_model=UserSchema)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.patch("/me", response_model=UserSchema)
def update_me(data: ProfileUpdateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return user_service.update_own_profile(db, data, current_user)

@router.put("/me/password", response_model=dict)
def change_password(data: PasswordChangeSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user_service.change_own_password(db, data, current_user)
    return {"message": "Password changed successfully"}