from uuid import UUID
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from src.config import settings
from src.crud import user as user_crud
from src.crud import auth_session as auth_session_crud
from src.services.user_service import ensure_unique_credentials
from src.models.user import User
from src.models.auth_session import AuthSession, RefreshToken
from src.schemas.user_schema import UserCreateSchema, UserLoginSchema
from src.utils.password import hash_password, verify_password
from src.utils.jwt_utils import create_access_token
from src.utils.refresh_token import generate_refresh_token, hash_refresh_token
from src.utils.datetime_utils import as_utc
from src.utils.app_error import UnauthorizedError

SESSION_EXPIRED = "Session expired, please log in again"


def _issue_refresh_token(db: Session, auth_session: AuthSession, now: datetime) -> str:
    raw_token = generate_refresh_token()
    expires_at = min(now + timedelta(days=settings.REFRESH_TOKEN_EXPIRATION_DAYS), as_utc(auth_session.expires_at))
    auth_session_crud.create_refresh_token(db, RefreshToken(
        session_id=auth_session.id,
        token_hash=hash_refresh_token(raw_token),
        expires_at=expires_at,
    ))
    return raw_token


def _start_session(db: Session, user: User) -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    auth_session = auth_session_crud.create_session(db, AuthSession(
        user_id=user.id,
        expires_at=now + timedelta(days=settings.SESSION_MAX_AGE_DAYS),
    ))
    refresh_token = _issue_refresh_token(db, auth_session, now)
    return create_access_token(user.id, auth_session.id), refresh_token


def register(db: Session, data: UserCreateSchema) -> tuple[User, str, str]:
    ensure_unique_credentials(db, data.email, data.username)

    hashed_password = hash_password(data.password)
    new_user = User(
        username=data.username,
        email=data.email,
        password_hash=hashed_password
    )
    created_user = user_crud.create_user(db, new_user)
    access_token, refresh_token = _start_session(db, created_user)
    return created_user, access_token, refresh_token


def login(db: Session, data: UserLoginSchema) -> tuple[User, str, str]:
    user = user_crud.find_user_by_email(db, data.email)
    if not user or not verify_password(data.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")

    access_token, refresh_token = _start_session(db, user)
    return user, access_token, refresh_token


def refresh(db: Session, raw_token: str | None) -> tuple[User, str, str]:
    if not raw_token:
        raise UnauthorizedError(SESSION_EXPIRED)

    token = auth_session_crud.find_refresh_token_by_hash(db, hash_refresh_token(raw_token))
    if not token:
        raise UnauthorizedError(SESSION_EXPIRED)

    now = datetime.now(timezone.utc)
    auth_session = auth_session_crud.find_session_by_id(db, token.session_id)
    if not auth_session or auth_session.revoked_at is not None or as_utc(auth_session.expires_at) <= now:
        raise UnauthorizedError(SESSION_EXPIRED)

    if token.used_at is not None:
        # Reuse right after a rotation is two tabs racing; reuse later means the token was stolen.
        if now - as_utc(token.used_at) > timedelta(seconds=settings.REFRESH_REUSE_GRACE_SECONDS):
            auth_session_crud.revoke_session(db, auth_session, now)
        raise UnauthorizedError(SESSION_EXPIRED)

    if as_utc(token.expires_at) <= now:
        raise UnauthorizedError(SESSION_EXPIRED)

    if not auth_session_crud.mark_refresh_token_used(db, token.id, now):
        raise UnauthorizedError(SESSION_EXPIRED)

    user = user_crud.find_user_by_id(db, auth_session.user_id)
    if not user:
        raise UnauthorizedError(SESSION_EXPIRED)

    new_refresh_token = _issue_refresh_token(db, auth_session, now)
    return user, create_access_token(user.id, auth_session.id), new_refresh_token


def logout(db: Session, raw_token: str | None) -> None:
    if not raw_token:
        return
    token = auth_session_crud.find_refresh_token_by_hash(db, hash_refresh_token(raw_token))
    if not token:
        return
    auth_session = auth_session_crud.find_session_by_id(db, token.session_id)
    if auth_session:
        auth_session_crud.revoke_session(db, auth_session, datetime.now(timezone.utc))


def get_active_session(db: Session, user_id: UUID, session_id: UUID) -> AuthSession:
    auth_session = auth_session_crud.find_session_by_id(db, session_id)
    if (
        not auth_session
        or auth_session.user_id != user_id
        or auth_session.revoked_at is not None
        or as_utc(auth_session.expires_at) <= datetime.now(timezone.utc)
    ):
        raise UnauthorizedError(SESSION_EXPIRED)
    return auth_session


def get_me(db: Session, user_id: UUID) -> User:
    user = user_crud.find_user_by_id(db, user_id)
    if not user:
        raise UnauthorizedError("User not found")
    return user
