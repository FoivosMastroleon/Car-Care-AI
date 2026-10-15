from uuid import UUID
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from src.config import settings
from src.crud import user as user_crud
from src.crud import auth_session as auth_session_crud
from src.crud import login_attempt as login_attempt_crud
from src.services.user_service import ensure_unique_credentials
from src.models.user import User
from src.models.auth_session import AuthSession, RefreshToken
from src.schemas.user_schema import UserCreateSchema, UserLoginSchema
from src.utils.password import hash_password, verify_password, DUMMY_PASSWORD_HASH
from src.utils.jwt_utils import create_access_token
from src.utils.refresh_token import generate_refresh_token, hash_refresh_token
from src.utils.datetime_utils import as_utc
from src.utils.app_error import UnauthorizedError, TooManyRequestsError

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
    # Sessions that ended (revoked or expired) are kept for a while to show when and why,
    # then deleted together with their refresh tokens. Done here so it needs no scheduled job.
    auth_session_crud.delete_stale_auth_data(db, now - timedelta(days=settings.SESSION_CLEANUP_AFTER_DAYS))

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


def _check_login_limits(db: Session, email: str, ip_address: str, now: datetime) -> None:
    limits = [
        (settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP, settings.LOGIN_EMAIL_AND_IP_WINDOW_MINUTES, {"email": email, "ip_address": ip_address}),
        (settings.LOGIN_MAX_FAILURES_PER_IP, settings.LOGIN_IP_WINDOW_MINUTES, {"ip_address": ip_address}),
        (settings.LOGIN_MAX_FAILURES_PER_EMAIL, settings.LOGIN_EMAIL_WINDOW_MINUTES, {"email": email}),
    ]
    retry_after = 0
    for max_failures, window_minutes, filters in limits:
        window = timedelta(minutes=window_minutes)
        failures = login_attempt_crud.find_recent_failure_times(db, now - window, max_failures, **filters)
        if len(failures) >= max_failures:
            # The block lifts when the oldest of the last max_failures attempts leaves the window.
            seconds = int((as_utc(failures[-1]) + window - now).total_seconds()) + 1
            retry_after = max(retry_after, seconds)

    if retry_after:
        # One message for every limit, so the response does not tell which one was hit.
        minutes = -(-retry_after // 60)
        raise TooManyRequestsError(f"Too many login attempts. Try again in {minutes} minute{'s' if minutes != 1 else ''}.", retry_after=retry_after)


def login(db: Session, data: UserLoginSchema, ip_address: str) -> tuple[User, str, str]:
    email = data.email
    now = datetime.now(timezone.utc)
    _check_login_limits(db, email, ip_address, now)

    user = user_crud.find_user_by_email(db, email)
    # Always run bcrypt, so an unknown email is as slow as a wrong password.
    password_ok = verify_password(data.password, user.password_hash if user else DUMMY_PASSWORD_HASH)
    if not user or not password_ok:
        oldest_window = max(settings.LOGIN_EMAIL_AND_IP_WINDOW_MINUTES, settings.LOGIN_IP_WINDOW_MINUTES, settings.LOGIN_EMAIL_WINDOW_MINUTES)
        login_attempt_crud.delete_failures_before(db, now - timedelta(minutes=oldest_window))
        login_attempt_crud.record_failed_login(db, email, ip_address, now)
        raise UnauthorizedError("Invalid email or password")

    login_attempt_crud.clear_failures(db, email, ip_address)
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
