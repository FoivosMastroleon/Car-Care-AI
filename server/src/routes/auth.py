from fastapi import APIRouter, Cookie, Depends, Request, Response
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user, get_current_session, require_csrf_header
from src.schemas.user_schema import (
    UserCreateSchema,
    UserLoginSchema,
    UserSchema,
    TokenSchema,
    ProfileUpdateSchema,
    PasswordChangeSchema,
)
from src.services import auth_service, user_service
from src.models.user import User
from src.models.auth_session import AuthSession
from src.utils.auth_cookie import REFRESH_COOKIE_NAME, set_refresh_cookie, clear_refresh_cookie


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenSchema)
def register(data: UserCreateSchema, response: Response, db: Session = Depends(get_db)):
    user, access_token, refresh_token = auth_service.register(db, data)
    set_refresh_cookie(response, refresh_token)
    return TokenSchema(access_token=access_token, token_type="bearer", user=user)


@router.post("/login", response_model=TokenSchema)
def login(data: UserLoginSchema, request: Request, response: Response, db: Session = Depends(get_db)):
    # Behind a reverse proxy this is the proxy's IP unless uvicorn runs with --proxy-headers.
    ip_address = request.client.host if request.client else "unknown"
    user, access_token, refresh_token = auth_service.login(db, data, ip_address)
    set_refresh_cookie(response, refresh_token)
    return TokenSchema(access_token=access_token, token_type="bearer", user=user)


@router.post("/refresh", response_model=TokenSchema, dependencies=[Depends(require_csrf_header)])
def refresh(response: Response, refresh_token: str | None = Cookie(None, alias=REFRESH_COOKIE_NAME), db: Session = Depends(get_db)):
    user, access_token, new_refresh_token = auth_service.refresh(db, refresh_token)
    set_refresh_cookie(response, new_refresh_token)
    return TokenSchema(access_token=access_token, token_type="bearer", user=user)


@router.post("/logout", response_model=dict, dependencies=[Depends(require_csrf_header)])
def logout(response: Response, refresh_token: str | None = Cookie(None, alias=REFRESH_COOKIE_NAME), db: Session = Depends(get_db)):
    auth_service.logout(db, refresh_token)
    clear_refresh_cookie(response)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserSchema)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.patch("/me", response_model=UserSchema)
def update_me(data: ProfileUpdateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return user_service.update_own_profile(db, data, current_user)

@router.put("/me/password", response_model=dict)
def change_password(data: PasswordChangeSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user), auth_session: AuthSession = Depends(get_current_session)):
    user_service.change_own_password(db, data, current_user, auth_session.id)
    return {"message": "Password changed successfully"}
