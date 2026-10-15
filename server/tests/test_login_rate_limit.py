from datetime import datetime, timedelta, timezone

import pytest

from src.config import settings
from src.models.login_attempt import LoginAttempt
from src.services import auth_service

EMAIL = "nikos@example.com"
PASSWORD = "secret123"


@pytest.fixture
def user(client):
    response = client.post("/api/auth/register", json={"username": "nikos", "email": EMAIL, "password": PASSWORD})
    assert response.status_code == 200


def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def fail_logins(client, times, email=EMAIL):
    for _ in range(times):
        assert login(client, email=email, password="wrong-pass").status_code == 401


def add_failures(db_session, times, email=EMAIL, ip_address="testclient", minutes_ago=0):
    created_at = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    db_session.add_all([LoginAttempt(email=email, ip_address=ip_address, created_at=created_at) for _ in range(times)])
    db_session.commit()


def test_blocks_after_max_failures_even_with_correct_password(client, user):
    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP)

    response = login(client)

    assert response.status_code == 429
    assert response.json()["detail"].startswith("Too many login attempts")
    assert 0 < int(response.headers["Retry-After"]) <= settings.LOGIN_EMAIL_AND_IP_WINDOW_MINUTES * 60 + 1


def test_failures_below_limit_still_allow_login(client, user):
    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP - 1)

    assert login(client).status_code == 200


def test_successful_login_resets_the_counter(client, user):
    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP - 1)
    login(client)

    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP - 1)

    assert login(client).status_code == 200


def test_email_is_case_insensitive_for_the_limit(client, user):
    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP - 1)
    fail_logins(client, 1, email=EMAIL.upper())

    assert login(client).status_code == 429


def test_unknown_emails_count_too(client):
    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP, email="nobody@example.com")

    assert login(client, email="nobody@example.com").status_code == 429


def test_old_failures_expire(client, db_session, user):
    add_failures(db_session, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP, minutes_ago=settings.LOGIN_EMAIL_AND_IP_WINDOW_MINUTES + 1)

    assert login(client).status_code == 200


def test_ip_limit_blocks_password_spraying(client, user, monkeypatch):
    monkeypatch.setattr(settings, "LOGIN_MAX_FAILURES_PER_IP", 3)
    for i in range(3):
        fail_logins(client, 1, email=f"victim{i}@example.com")

    response = login(client)

    assert response.status_code == 429


def test_email_limit_blocks_distributed_attack(client, db_session, user):
    for i in range(settings.LOGIN_MAX_FAILURES_PER_EMAIL):
        add_failures(db_session, 1, ip_address=f"10.0.0.{i}")

    assert login(client).status_code == 429


def test_other_email_from_same_ip_is_not_blocked_by_one_victim(client, user):
    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP, email="victim@example.com")

    assert login(client).status_code == 200


def test_same_message_for_every_limit(client, db_session, user, monkeypatch):
    fail_logins(client, settings.LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP)
    by_email_and_ip = login(client).json()["detail"]

    db_session.query(LoginAttempt).delete()
    db_session.commit()
    for i in range(settings.LOGIN_MAX_FAILURES_PER_EMAIL):
        add_failures(db_session, 1, ip_address=f"10.0.0.{i}")
    by_email = login(client).json()["detail"]

    assert by_email_and_ip.split(" Try again")[0] == by_email.split(" Try again")[0]


def test_unknown_email_still_runs_bcrypt(client, monkeypatch):
    checked_hashes = []
    real_verify = auth_service.verify_password

    def spy(password, password_hash):
        checked_hashes.append(password_hash)
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", spy)

    response = login(client, email="nobody@example.com")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"
    assert len(checked_hashes) == 1


def test_old_rows_are_cleaned_up(client, db_session, user):
    add_failures(db_session, 3, email="old@example.com", minutes_ago=24 * 60)

    fail_logins(client, 1)

    assert db_session.query(LoginAttempt).filter(LoginAttempt.email == "old@example.com").count() == 0
