import pytest


def add_expense(client, headers, vehicle_id, amount="10.00", category="fuel", date="2026-02-01"):
    response = client.post(f"/api/vehicles/{vehicle_id}/expenses", json={
        "category": category, "amount": amount, "date": date,
    }, headers=headers)
    assert response.status_code == 200
    return response.json()


def add_vehicle(client, headers, plate, vin, make="Honda"):
    response = client.post("/api/vehicles", json={
        "make": make, "model": "Jazz", "year": 2015, "fuelType": "petrol",
        "licensePlate": plate, "vin": vin, "mileage": 120000,
    }, headers=headers)
    assert response.status_code == 200
    return response.json()


# --- Page parameters ---

def test_default_page_size_is_20_with_total(client, auth_headers, vehicle):
    for _ in range(25):
        add_expense(client, auth_headers, vehicle["id"])

    body = client.get(f"/api/vehicles/{vehicle['id']}/expenses", headers=auth_headers).json()

    assert len(body["items"]) == 20
    assert body["total"] == 25
    assert body["page"] == 1
    assert body["pageSize"] == 20


def test_second_page_has_the_rest_without_overlap(client, auth_headers, vehicle):
    for day in range(1, 26):
        add_expense(client, auth_headers, vehicle["id"], date=f"2026-01-{day:02d}")
    url = f"/api/vehicles/{vehicle['id']}/expenses"

    first = client.get(url, headers=auth_headers).json()["items"]
    second = client.get(url, params={"page": 2}, headers=auth_headers).json()["items"]

    assert len(second) == 5
    assert {e["id"] for e in first}.isdisjoint({e["id"] for e in second})
    assert first[0]["date"] == "2026-01-25"
    assert second[-1]["date"] == "2026-01-01"


def test_page_after_the_end_is_empty(client, auth_headers, vehicle):
    add_expense(client, auth_headers, vehicle["id"])

    body = client.get(f"/api/vehicles/{vehicle['id']}/expenses", params={"page": 5}, headers=auth_headers).json()

    assert body["items"] == []
    assert body["total"] == 1


@pytest.mark.parametrize("params", [{"page": 0}, {"pageSize": 0}, {"pageSize": 101}])
def test_invalid_page_parameters_return_422(client, auth_headers, vehicle, params):
    response = client.get(f"/api/vehicles/{vehicle['id']}/expenses", params=params, headers=auth_headers)

    assert response.status_code == 422


def test_records_are_paginated(client, auth_headers, vehicle):
    for _ in range(3):
        client.post(f"/api/vehicles/{vehicle['id']}/maintenance-records", json={
            "title": "Oil change", "serviceDate": "2026-01-10", "mileageAtService": 80000,
        }, headers=auth_headers)

    body = client.get(f"/api/vehicles/{vehicle['id']}/maintenance-records", params={"pageSize": 2}, headers=auth_headers).json()

    assert len(body["items"]) == 2
    assert body["total"] == 3


# --- Expense summary ---

def test_summary_totals_by_category(client, auth_headers, vehicle):
    add_expense(client, auth_headers, vehicle["id"], amount="0.10", category="fuel")
    add_expense(client, auth_headers, vehicle["id"], amount="0.20", category="fuel")
    add_expense(client, auth_headers, vehicle["id"], amount="100.00", category="insurance")

    summary = client.get(f"/api/vehicles/{vehicle['id']}/expenses/summary", headers=auth_headers).json()

    assert summary["total"] == "100.30"
    assert summary["count"] == 3
    assert summary["byCategory"] == [
        {"category": "insurance", "total": "100.00", "count": 1},
        {"category": "fuel", "total": "0.30", "count": 2},
    ]


def test_summary_covers_every_page(client, auth_headers, vehicle):
    for _ in range(25):
        add_expense(client, auth_headers, vehicle["id"], amount="2.00")

    summary = client.get(f"/api/vehicles/{vehicle['id']}/expenses/summary", headers=auth_headers).json()

    assert summary["total"] == "50.00"
    assert summary["count"] == 25


def test_summary_of_vehicle_without_expenses(client, auth_headers, vehicle):
    summary = client.get(f"/api/vehicles/{vehicle['id']}/expenses/summary", headers=auth_headers).json()

    assert summary == {"total": "0.00", "count": 0, "byCategory": []}


def test_summary_of_foreign_vehicle_returns_403(client, register_user, vehicle):
    other_headers = register_user(username="maria")

    response = client.get(f"/api/vehicles/{vehicle['id']}/expenses/summary", headers=other_headers)

    assert response.status_code == 403


# --- Admin lists ---

def test_admin_users_search_matches_username_and_email(client, admin_headers, register_user):
    register_user(username="maria", email="maria@example.com")
    register_user(username="giorgos", email="g.papas@work.gr")

    by_username = client.get("/api/admin/users", params={"search": "MAR"}, headers=admin_headers).json()
    by_email = client.get("/api/admin/users", params={"search": "work.gr"}, headers=admin_headers).json()

    assert [u["username"] for u in by_username["items"]] == ["maria"]
    assert by_username["total"] == 1
    assert [u["username"] for u in by_email["items"]] == ["giorgos"]


def test_search_treats_wildcards_literally(client, admin_headers, register_user):
    register_user(username="maria")

    for term in ("%", "_"):
        body = client.get("/api/admin/users", params={"search": term}, headers=admin_headers).json()
        assert body["total"] == 0


def test_admin_vehicles_include_owner_and_search_by_owner(client, admin_headers, register_user, vehicle):
    maria_headers = register_user(username="maria")
    add_vehicle(client, maria_headers, "XYZ-9999", "OTHERVIN123456789")

    all_vehicles = client.get("/api/admin/vehicles", headers=admin_headers).json()
    by_owner = client.get("/api/admin/vehicles", params={"search": "maria"}, headers=admin_headers).json()
    by_plate = client.get("/api/admin/vehicles", params={"search": "abc-12"}, headers=admin_headers).json()

    assert all_vehicles["total"] == 2
    assert {v["owner"]["username"] for v in all_vehicles["items"]} == {"nikos", "maria"}
    assert [v["licensePlate"] for v in by_owner["items"]] == ["XYZ-9999"]
    assert [v["licensePlate"] for v in by_plate["items"]] == ["ABC-1234"]


def test_admin_rules_filter_by_scope(client, auth_headers, admin_headers, vehicle):
    client.post("/api/maintenance-rules", json={"category": "engine", "ruleName": "System", "intervalKm": 10000}, headers=admin_headers)
    client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={"category": "engine", "ruleName": "Custom", "intervalKm": 5000}, headers=auth_headers)

    system = client.get("/api/admin/maintenance-rules", params={"scope": "system"}, headers=admin_headers).json()
    everything = client.get("/api/admin/maintenance-rules", headers=admin_headers).json()

    assert [r["ruleName"] for r in system] == ["System"]
    assert len(everything) == 2


def test_admin_records_and_expenses_are_paginated(client, auth_headers, admin_headers, vehicle):
    client.post(f"/api/vehicles/{vehicle['id']}/maintenance-records", json={
        "title": "Oil change", "serviceDate": "2026-01-10", "mileageAtService": 80000, "cost": "40.00",
    }, headers=auth_headers)

    records = client.get("/api/admin/maintenance-records", headers=admin_headers).json()
    expenses = client.get("/api/admin/expenses", headers=admin_headers).json()

    assert records["total"] == 1
    assert expenses["total"] == 1


# --- Conversations ---

def test_conversations_are_paginated(client, auth_headers, monkeypatch):
    from src.utils import gemini_client
    monkeypatch.setattr(gemini_client, "generate_reply", lambda system_instruction, history: "Reply")
    for i in range(3):
        client.post("/api/assistant/conversations", json={"message": f"Question {i}"}, headers=auth_headers)

    body = client.get("/api/assistant/conversations", params={"pageSize": 2}, headers=auth_headers).json()

    assert len(body["items"]) == 2
    assert body["total"] == 3
