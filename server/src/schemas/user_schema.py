from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import EmailStr, ConfigDict
from src.schemas.base_schema import CamelModel

from src.models.user import RoleEnum


class UserCreateSchema(CamelModel):
    username: str
    email: EmailStr
    password: str

class UserLoginSchema(CamelModel):
    email: EmailStr
    password: str


class UserSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    email: EmailStr
    role: RoleEnum
    created_at: datetime
    updated_at: datetime


class UserUpdateSchema(CamelModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

class UserRoleUpdateSchema(CamelModel):
    role: RoleEnum

class TokenSchema(CamelModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSchema    