from datetime import datetime
from sqlalchemy.orm import Session
from src.models.login_attempt import LoginAttempt


def find_recent_failure_times(db: Session, since: datetime, limit: int, email: str | None = None, ip_address: str | None = None) -> list[datetime]:
    query = db.query(LoginAttempt.created_at).filter(LoginAttempt.created_at >= since)
    if email is not None:
        query = query.filter(LoginAttempt.email == email)
    if ip_address is not None:
        query = query.filter(LoginAttempt.ip_address == ip_address)
    return [row.created_at for row in query.order_by(LoginAttempt.created_at.desc()).limit(limit).all()]

def record_failed_login(db: Session, email: str, ip_address: str, now: datetime) -> None:
    db.add(LoginAttempt(email=email, ip_address=ip_address, created_at=now))
    db.commit()

def clear_failures(db: Session, email: str, ip_address: str) -> None:
    db.query(LoginAttempt).filter(LoginAttempt.email == email, LoginAttempt.ip_address == ip_address).delete(synchronize_session=False)
    db.commit()

def delete_failures_before(db: Session, before: datetime) -> None:
    db.query(LoginAttempt).filter(LoginAttempt.created_at < before).delete(synchronize_session=False)
    db.commit()
