from uuid import UUID
from fastapi import Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from src.models.user import User, RoleEnum
from src.models.auth_session import AuthSession
from sqlalchemy.orm import Session

from src.database import get_db
from src.services import auth_service
from src.utils.app_error import UnauthorizedError, ForbiddenError
from src.utils.jwt_utils import decode_access_token


oauth2_scheme = HTTPBearer()

def get_current_session(credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> AuthSession:
    token = credentials.credentials

    try:
        payload = decode_access_token(token)
    except ValueError:
        raise UnauthorizedError("Invalid or expired token")

    try:
        user_id = UUID(payload.get("sub"))
        session_id = UUID(payload.get("sid"))
    except (TypeError, ValueError):
        raise UnauthorizedError("Invalid or expired token")

    return auth_service.get_active_session(db, user_id, session_id)

def get_current_user(auth_session: AuthSession = Depends(get_current_session), db: Session = Depends(get_db)) -> User:
    return auth_service.get_me(db, auth_session.user_id)

def require_csrf_header(x_requested_with: str | None = Header(None)) -> None:
    # Browsers only let a page send a custom header cross-origin after a CORS preflight,
    # which our CORS settings only allow for the frontend.
    if x_requested_with != "XMLHttpRequest":
        raise ForbiddenError("Missing X-Requested-With header")

def is_admin(current_user: User = Depends(get_current_user)) -> bool:
    if current_user.role != RoleEnum.admin:
        raise ForbiddenError("You do not have permission to perform this action")
    return True

def require_role(*roles: RoleEnum):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role == RoleEnum.admin:
            return current_user
        if current_user.role not in roles:
            raise ForbiddenError("You do not have permission to perform this action")
        return current_user
    return dependency
