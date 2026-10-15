def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_change_username(client, auth_headers):
    response = client.patch("/api/auth/me", json={"username": "nikos2"}, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["username"] == "nikos2"
    assert client.get("/api/auth/me", headers=auth_headers).json()["username"] == "nikos2"


def test_change_username_strips_spaces(client, auth_headers):
    response = client.patch("/api/auth/me", json={"username": "  nikos2  "}, headers=auth_headers)

    assert response.json()["username"] == "nikos2"


def test_change_username_to_taken_returns_409(client, auth_headers, register_user):
    register_user(username="maria")

    response = client.patch("/api/auth/me", json={"username": "maria"}, headers=auth_headers)

    assert response.status_code == 409


def test_keep_same_username_is_allowed(client, auth_headers):
    response = client.patch("/api/auth/me", json={"username": "nikos"}, headers=auth_headers)

    assert response.status_code == 200


def test_change_password_then_login_with_new_one(client, auth_headers):
    response = client.put("/api/auth/me/password", json={
        "currentPassword": "secret123", "newPassword": "newsecret456",
    }, headers=auth_headers)
    assert response.status_code == 200

    assert login(client, "nikos@example.com", "secret123").status_code == 401
    assert login(client, "nikos@example.com", "newsecret456").status_code == 200


def test_change_password_with_wrong_current_returns_400(client, auth_headers):
    response = client.put("/api/auth/me/password", json={
        "currentPassword": "wrong-pass", "newPassword": "newsecret456",
    }, headers=auth_headers)

    assert response.status_code == 400
    assert response.json()["detail"] == "Current password is incorrect"


def test_change_password_to_same_returns_400(client, auth_headers):
    response = client.put("/api/auth/me/password", json={
        "currentPassword": "secret123", "newPassword": "secret123",
    }, headers=auth_headers)

    assert response.status_code == 400


def test_change_password_too_short_returns_422(client, auth_headers):
    response = client.put("/api/auth/me/password", json={
        "currentPassword": "secret123", "newPassword": "123",
    }, headers=auth_headers)

    assert response.status_code == 422


def test_user_without_username_can_add_one_later(client):
    token = client.post("/api/auth/register", json={"email": "nouser@example.com", "password": "secret123"}).json()["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.patch("/api/auth/me", json={"username": "newname"}, headers=headers)

    assert response.status_code == 200
    assert response.json()["username"] == "newname"


def test_username_can_be_removed(client, auth_headers):
    response = client.patch("/api/auth/me", json={"username": ""}, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["username"] is None


def test_username_too_short_returns_422(client, auth_headers):
    response = client.patch("/api/auth/me", json={"username": "a"}, headers=auth_headers)

    assert response.status_code == 422
