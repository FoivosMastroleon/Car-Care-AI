from uuid import UUID
from datetime import datetime
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from src.models.auth_session import AuthSession, RefreshToken


def find_session_by_id(db: Session, session_id: UUID) -> AuthSession | None:
    return db.query(AuthSession).filter(AuthSession.id == session_id).first()

def create_session(db: Session, auth_session: AuthSession) -> AuthSession:
    db.add(auth_session)
    db.commit()
    db.refresh(auth_session)
    return auth_session

def revoke_session(db: Session, auth_session: AuthSession, now: datetime) -> None:
    if auth_session.revoked_at is None:
        auth_session.revoked_at = now
        db.commit()

def revoke_user_sessions(db: Session, user_id: UUID, now: datetime, except_session_id: UUID | None = None) -> None:
    query = db.query(AuthSession).filter(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
    if except_session_id is not None:
        query = query.filter(AuthSession.id != except_session_id)
    query.update({AuthSession.revoked_at: now}, synchronize_session=False)
    db.commit()


def find_refresh_token_by_hash(db: Session, token_hash: str) -> RefreshToken | None:
    return db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()

def create_refresh_token(db: Session, refresh_token: RefreshToken) -> RefreshToken:
    db.add(refresh_token)
    db.commit()
    db.refresh(refresh_token)
    return refresh_token

def delete_stale_auth_data(db: Session, before: datetime) -> None:
    stale_session_ids = select(AuthSession.id).where(or_(AuthSession.revoked_at < before, AuthSession.expires_at < before))
    db.query(RefreshToken).filter(
        or_(RefreshToken.session_id.in_(stale_session_ids), RefreshToken.expires_at < before)
    ).delete(synchronize_session=False)
    db.query(AuthSession).filter(AuthSession.id.in_(stale_session_ids)).delete(synchronize_session=False)
    db.commit()

def mark_refresh_token_used(db: Session, token_id: UUID, now: datetime) -> bool:
    updated = db.query(RefreshToken).filter(
        RefreshToken.id == token_id,
        RefreshToken.used_at.is_(None),
    ).update({RefreshToken.used_at: now}, synchronize_session=False)
    db.commit()
    return updated == 1
