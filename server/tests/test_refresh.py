import uuid
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from src.config import settings
from src.models.auth_session import AuthSession, RefreshToken

CSRF = {"X-Requested-With": "XMLHttpRequest"}
CREDENTIALS = {"email": "nikos@example.com", "password": "secret123"}


@pytest.fixture
def logged_in(client):
    response = client.post("/api/auth/register", json={"username": "nikos", **CREDENTIALS})
    assert response.status_code == 200
    return response.json()["accessToken"]


def bearer(access_token):
    return {"Authorization": f"Bearer {access_token}"}


def refresh(client):
    return client.post("/api/auth/refresh", headers=CSRF)


def use_cookie(client, value):
    client.cookies.clear()
    client.cookies.set("refresh_token", value, path="/api/auth")


def me_status(client, access_token):
    return client.get("/api/auth/me", headers=bearer(access_token)).status_code


# --- Cookie and token format ---

def test_login_sets_secure_refresh_cookie(client, logged_in):
    response = client.post("/api/auth/login", json=CREDENTIALS)

    cookie = response.headers["set-cookie"]
    assert "refresh_token=" in cookie
    assert "HttpOnly" in cookie
    assert "Path=/api/auth" in cookie
    assert "SameSite=strict" in cookie


def test_access_token_has_session_and_no_role(logged_in):
    payload = jwt.get_unverified_claims(logged_in)

    assert payload["type"] == "access"
    assert "sid" in payload
    assert "role" not in payload


def test_token_without_session_is_rejected(client, logged_in):
    payload = jwt.get_unverified_claims(logged_in)
    del payload["sid"]
    forged = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    assert me_status(client, forged) == 401


def test_token_of_other_type_is_rejected(client, logged_in):
    payload = jwt.get_unverified_claims(logged_in)
    payload["type"] = "refresh"
    forged = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    assert me_status(client, forged) == 401


# --- Refresh ---

def test_refresh_returns_new_access_token_and_rotates_cookie(client, logged_in):
    old_cookie = client.cookies["refresh_token"]

    response = refresh(client)

    assert response.status_code == 200
    new_access = response.json()["accessToken"]
    assert response.json()["user"]["username"] == "nikos"
    assert client.cookies["refresh_token"] != old_cookie
    assert me_status(client, new_access) == 200


def test_refresh_without_csrf_header_returns_403(client, logged_in):
    response = client.post("/api/auth/refresh")

    assert response.status_code == 403


def test_refresh_without_cookie_returns_401(client, logged_in):
    client.cookies.clear()

    assert refresh(client).status_code == 401


def test_refresh_with_unknown_token_returns_401(client, logged_in):
    use_cookie(client, "not-a-real-token")

    assert refresh(client).status_code == 401


def test_refresh_with_expired_token_returns_401(client, db_session, logged_in):
    db_session.query(RefreshToken).update({RefreshToken.expires_at: datetime.now(timezone.utc) - timedelta(seconds=1)})
    db_session.commit()

    assert refresh(client).status_code == 401


def test_session_older_than_max_age_is_rejected(client, db_session, logged_in):
    db_session.query(AuthSession).update({AuthSession.expires_at: datetime.now(timezone.utc) - timedelta(seconds=1)})
    db_session.commit()

    assert refresh(client).status_code == 401
    assert me_status(client, logged_in) == 401


# --- Reuse detection ---

def test_reuse_within_grace_period_keeps_session(client, logged_in):
    old_cookie = client.cookies["refresh_token"]
    response = refresh(client)
    new_cookie = client.cookies["refresh_token"]
    new_access = response.json()["accessToken"]

    use_cookie(client, old_cookie)
    assert refresh(client).status_code == 401

    assert me_status(client, new_access) == 200
    use_cookie(client, new_cookie)
    assert refresh(client).status_code == 200


def test_reuse_after_grace_period_revokes_session(client, logged_in, monkeypatch):
    old_cookie = client.cookies["refresh_token"]
    response = refresh(client)
    new_cookie = client.cookies["refresh_token"]
    new_access = response.json()["accessToken"]
    monkeypatch.setattr(settings, "REFRESH_REUSE_GRACE_SECONDS", -1)

    use_cookie(client, old_cookie)
    assert refresh(client).status_code == 401

    assert me_status(client, new_access) == 401
    use_cookie(client, new_cookie)
    assert refresh(client).status_code == 401


def test_theft_only_revokes_the_affected_session(client, logged_in, monkeypatch):
    laptop_cookie = client.cookies["refresh_token"]
    client.cookies.clear()
    phone_access = client.post("/api/auth/login", json=CREDENTIALS).json()["accessToken"]

    use_cookie(client, laptop_cookie)
    refresh(client)
    monkeypatch.setattr(settings, "REFRESH_REUSE_GRACE_SECONDS", -1)
    use_cookie(client, laptop_cookie)
    refresh(client)

    assert me_status(client, phone_access) == 200


# --- Logout ---

def test_logout_revokes_access_token_immediately(client, logged_in):
    assert me_status(client, logged_in) == 200

    response = client.post("/api/auth/logout", headers=CSRF)

    assert response.status_code == 200
    assert me_status(client, logged_in) == 401


def test_logout_clears_cookie_and_blocks_refresh(client, logged_in):
    old_cookie = client.cookies["refresh_token"]

    response = client.post("/api/auth/logout", headers=CSRF)

    assert 'refresh_token=""' in response.headers["set-cookie"]
    use_cookie(client, old_cookie)
    assert refresh(client).status_code == 401


def test_logout_without_cookie_still_succeeds(client):
    assert client.post("/api/auth/logout", headers=CSRF).status_code == 200


def test_logout_without_csrf_header_returns_403(client, logged_in):
    assert client.post("/api/auth/logout").status_code == 403
    assert me_status(client, logged_in) == 200


# --- Password change ---

def test_password_change_logs_out_other_sessions_only(client, logged_in):
    client.cookies.clear()
    phone_access = client.post("/api/auth/login", json=CREDENTIALS).json()["accessToken"]
    phone_cookie = client.cookies["refresh_token"]

    response = client.put("/api/auth/me/password", json={
        "currentPassword": "secret123", "newPassword": "newsecret456",
    }, headers=bearer(phone_access))

    assert response.status_code == 200
    assert me_status(client, logged_in) == 401
    assert me_status(client, phone_access) == 200
    use_cookie(client, phone_cookie)
    assert refresh(client).status_code == 200


# --- Cleanup of ended sessions ---

def add_session(db_session, user_id, *, revoked_days_ago=None, expired_days_ago=None, token_expired_days_ago=None):
    now = datetime.now(timezone.utc)
    auth_session = AuthSession(
        user_id=user_id,
        expires_at=now - timedelta(days=expired_days_ago) if expired_days_ago is not None else now + timedelta(days=30),
        revoked_at=now - timedelta(days=revoked_days_ago) if revoked_days_ago is not None else None,
    )
    db_session.add(auth_session)
    db_session.flush()
    token_expires = now - timedelta(days=token_expired_days_ago) if token_expired_days_ago is not None else now + timedelta(days=7)
    db_session.add(RefreshToken(session_id=auth_session.id, token_hash=uuid.uuid4().hex * 2, expires_at=token_expires))
    db_session.commit()
    return auth_session.id


def test_login_deletes_long_ended_sessions_and_their_tokens(client, db_session, logged_in):
    user_id = uuid.UUID(client.get("/api/auth/me", headers=bearer(logged_in)).json()["id"])
    old_revoked = add_session(db_session, user_id, revoked_days_ago=31)
    old_expired = add_session(db_session, user_id, expired_days_ago=31)
    recently_revoked = add_session(db_session, user_id, revoked_days_ago=1)

    client.post("/api/auth/login", json=CREDENTIALS)

    remaining = {s.id for s in db_session.query(AuthSession).all()}
    assert old_revoked not in remaining
    assert old_expired not in remaining
    assert recently_revoked in remaining
    orphan_tokens = db_session.query(RefreshToken).filter(RefreshToken.session_id.in_([old_revoked, old_expired])).count()
    assert orphan_tokens == 0


def test_cleanup_keeps_active_sessions_working(client, db_session, logged_in):
    user_id = uuid.UUID(client.get("/api/auth/me", headers=bearer(logged_in)).json()["id"])
    active_session = add_session(db_session, user_id, token_expired_days_ago=31)

    client.cookies.clear()
    client.post("/api/auth/login", json=CREDENTIALS)

    assert db_session.get(AuthSession, active_session) is not None
    assert db_session.query(RefreshToken).filter(RefreshToken.session_id == active_session).count() == 0
    assert me_status(client, logged_in) == 200
