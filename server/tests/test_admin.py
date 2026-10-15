import pytest

ADMIN_LIST_ENDPOINTS = [
    "/api/admin/stats",
    "/api/admin/users",
    "/api/admin/vehicles",
    "/api/admin/maintenance-rules",
    "/api/admin/maintenance-records",
    "/api/admin/expenses",
]


@pytest.mark.parametrize("url", ADMIN_LIST_ENDPOINTS)
def test_owner_cannot_access_admin_endpoints(client, auth_headers, url):
    response = client.get(url, headers=auth_headers)

    assert response.status_code == 403


@pytest.mark.parametrize("url", ADMIN_LIST_ENDPOINTS)
def test_admin_can_access_admin_endpoints(client, admin_headers, url):
    response = client.get(url, headers=admin_headers)

    assert response.status_code == 200


def test_admin_sees_all_users_vehicles(client, admin_headers, register_user, vehicle):
    other_headers = register_user(username="maria")
    client.post("/api/vehicles", json={
        "make": "Honda", "model": "Jazz", "year": 2015, "fuelType": "petrol",
        "licensePlate": "XYZ-9999", "vin": "OTHERVIN123456789", "mileage": 120000,
    }, headers=other_headers)

    response = client.get("/api/admin/vehicles", headers=admin_headers)

    assert len(response.json()["items"]) == 2


def test_admin_creates_user_with_role(client, admin_headers):
    response = client.post("/api/admin/users", json={
        "username": "mechanic1", "email": "mechanic1@example.com", "password": "secret123", "role": "mechanic",
    }, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["role"] == "mechanic"
    login = client.post("/api/auth/login", json={"email": "mechanic1@example.com", "password": "secret123"})
    assert login.status_code == 200


def test_admin_changes_user_role(client, admin_headers, register_user):
    register_user(username="maria")
    maria = next(u for u in client.get("/api/admin/users", headers=admin_headers).json()["items"] if u["username"] == "maria")

    response = client.patch(f"/api/admin/users/{maria['id']}/role", json={"role": "admin"}, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_admin_cannot_change_own_role(client, admin_headers):
    me = client.get("/api/auth/me", headers=admin_headers).json()

    response = client.patch(f"/api/admin/users/{me['id']}/role", json={"role": "owner"}, headers=admin_headers)

    assert response.status_code == 400


def test_promoted_user_gets_admin_access_with_old_token(client, admin_headers, register_user):
    maria_headers = register_user(username="maria")
    assert client.get("/api/admin/users", headers=maria_headers).status_code == 403

    maria = next(u for u in client.get("/api/admin/users", headers=admin_headers).json()["items"] if u["username"] == "maria")
    client.patch(f"/api/admin/users/{maria['id']}/role", json={"role": "admin"}, headers=admin_headers)

    assert client.get("/api/admin/users", headers=maria_headers).status_code == 200


def test_stats_counts(client, auth_headers, admin_headers, vehicle):
    client.post("/api/maintenance-rules", json={"category": "engine", "ruleName": "Oil", "intervalKm": 10000}, headers=admin_headers)
    client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={"category": "engine", "ruleName": "Mine", "intervalKm": 5000}, headers=auth_headers)
    client.post(f"/api/vehicles/{vehicle['id']}/maintenance-records", json={
        "title": "Oil change", "serviceDate": "2026-01-10", "mileageAtService": 80000, "cost": "40.00",
    }, headers=auth_headers)
    client.post(f"/api/vehicles/{vehicle['id']}/expenses", json={
        "category": "fuel", "amount": "60.50", "date": "2026-02-01",
    }, headers=auth_headers)

    stats = client.get("/api/admin/stats", headers=admin_headers).json()

    assert stats["totalUsers"] == 2
    assert stats["usersByRole"] == {"owner": 1, "mechanic": 0, "admin": 1}
    assert stats["totalVehicles"] == 1
    assert stats["totalMaintenanceRecords"] == 1
    assert stats["totalExpenses"] == 2
    assert float(stats["totalExpenseAmount"]) == 100.50
    assert stats["systemRules"] == 1
    assert stats["customRules"] == 1
