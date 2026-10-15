USER = {"username": "nikos", "email": "nikos@example.com", "password": "secret123"}


def register(client, **overrides):
    return client.post("/api/auth/register", json={**USER, **overrides})


def test_register_returns_token_and_user(client):
    response = register(client)

    assert response.status_code == 200
    body = response.json()
    assert body["accessToken"]
    assert body["tokenType"] == "bearer"
    assert body["user"]["email"] == USER["email"]
    assert body["user"]["role"] == "owner"
    assert "password" not in body["user"]
    assert "passwordHash" not in body["user"]


def test_register_duplicate_email_returns_409(client):
    register(client)
    response = register(client, username="other")

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already exists"


def test_register_stores_email_in_lowercase(client):
    response = register(client, email="  Nikos@Example.COM ")

    assert response.json()["user"]["email"] == "nikos@example.com"


def test_register_same_email_with_other_case_returns_409(client):
    register(client)
    response = register(client, username="other", email="NIKOS@example.com")

    assert response.status_code == 409


def test_login_ignores_email_case(client):
    register(client)
    response = client.post("/api/auth/login", json={"email": "Nikos@Example.com", "password": USER["password"]})

    assert response.status_code == 200


def test_admin_created_user_email_is_lowercase(client, admin_headers):
    response = client.post("/api/admin/users", json={
        "username": "maria", "email": "Maria@Example.com", "password": "secret123",
    }, headers=admin_headers)

    assert response.json()["email"] == "maria@example.com"


def test_register_short_password_returns_422(client):
    response = register(client, password="123")

    assert response.status_code == 422


def test_login_with_correct_credentials(client):
    register(client)
    response = client.post("/api/auth/login", json={"email": USER["email"], "password": USER["password"]})

    assert response.status_code == 200
    assert response.json()["accessToken"]


def test_login_with_wrong_password_returns_401(client):
    register(client)
    response = client.post("/api/auth/login", json={"email": USER["email"], "password": "wrong-pass"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_me_returns_current_user(client):
    token = register(client).json()["accessToken"]
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["username"] == USER["username"]


def test_me_without_token_returns_401(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_me_with_invalid_token_returns_401(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401


# --- Username is optional ---

def test_register_with_email_and_password_only(client):
    response = client.post("/api/auth/register", json={"email": "nouser@example.com", "password": "secret123"})

    assert response.status_code == 200
    assert response.json()["user"]["username"] is None


def test_empty_username_is_stored_as_none(client):
    response = register(client, username="   ")

    assert response.json()["user"]["username"] is None


def test_many_users_can_have_no_username(client):
    client.post("/api/auth/register", json={"email": "first@example.com", "password": "secret123"})

    response = client.post("/api/auth/register", json={"email": "second@example.com", "password": "secret123"})

    assert response.status_code == 200


def test_given_username_must_still_be_unique(client):
    register(client)

    response = register(client, email="other@example.com")

    assert response.status_code == 409
