from uuid import UUID
from datetime import datetime
from typing import Annotated, Optional

from pydantic import AfterValidator, BeforeValidator, EmailStr, ConfigDict, Field
from src.schemas.base_schema import CamelModel

from src.models.user import RoleEnum

# Emails are stored and looked up in lowercase, so Nikos@x.com and nikos@x.com are the same account.
NormalizedEmail = Annotated[EmailStr, AfterValidator(lambda email: email.strip().lower())]


def _normalize_username(value):
    # "" (an empty form field) means no username.
    if value is None:
        return None
    value = str(value).strip()
    return value or None


OptionalUsername = Annotated[
    Optional[Annotated[str, Field(min_length=2, max_length=50)]],
    BeforeValidator(_normalize_username),
]


class UserCreateSchema(CamelModel):
    username: OptionalUsername = None
    email: NormalizedEmail
    password: str = Field(min_length=6, max_length=128)

class AdminUserCreateSchema(UserCreateSchema):
    role: RoleEnum = RoleEnum.owner

class UserLoginSchema(CamelModel):
    email: NormalizedEmail
    password: str


class UserSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: Optional[str] = None
    email: EmailStr
    role: RoleEnum
    created_at: datetime
    updated_at: datetime


class ProfileUpdateSchema(CamelModel):
    # Required key, but it may be null or "" to remove the username and show the email instead.
    username: OptionalUsername

class PasswordChangeSchema(CamelModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)

class UserRoleUpdateSchema(CamelModel):
    role: RoleEnum

class TokenSchema(CamelModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSchema    