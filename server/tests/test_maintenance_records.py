from datetime import date, timedelta

RECORD = {"title": "Oil change", "serviceDate": "2026-01-10", "mileageAtService": 80000}


def create_record(client, headers, vehicle_id, **overrides):
    return client.post(f"/api/vehicles/{vehicle_id}/maintenance-records", json={**RECORD, **overrides}, headers=headers)


def test_create_record(client, auth_headers, vehicle):
    response = create_record(client, auth_headers, vehicle["id"])

    assert response.status_code == 200
    assert response.json()["title"] == RECORD["title"]
    assert response.json()["vehicleId"] == vehicle["id"]


def test_future_service_date_returns_400(client, auth_headers, vehicle):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = create_record(client, auth_headers, vehicle["id"], serviceDate=tomorrow)

    assert response.status_code == 400


def test_higher_mileage_updates_vehicle(client, auth_headers, vehicle):
    create_record(client, auth_headers, vehicle["id"], mileageAtService=95000)

    updated_vehicle = client.get(f"/api/vehicles/{vehicle['id']}", headers=auth_headers).json()
    assert updated_vehicle["mileage"] == 95000


def test_lower_mileage_keeps_vehicle_mileage(client, auth_headers, vehicle):
    create_record(client, auth_headers, vehicle["id"], mileageAtService=50000)

    updated_vehicle = client.get(f"/api/vehicles/{vehicle['id']}", headers=auth_headers).json()
    assert updated_vehicle["mileage"] == vehicle["mileage"]


def test_record_with_cost_creates_expense(client, auth_headers, vehicle):
    create_record(client, auth_headers, vehicle["id"], cost="45.50")

    expenses = client.get(f"/api/vehicles/{vehicle['id']}/expenses", headers=auth_headers).json()["items"]
    assert len(expenses) == 1
    assert expenses[0]["category"] == "maintenance"
    assert float(expenses[0]["amount"]) == 45.50


def test_delete_record_deletes_its_auto_expense(client, auth_headers, vehicle):
    record_id = create_record(client, auth_headers, vehicle["id"], cost="45.50").json()["id"]

    response = client.delete(f"/api/maintenance-records/{record_id}", headers=auth_headers)
    assert response.status_code == 200

    expenses = client.get(f"/api/vehicles/{vehicle['id']}/expenses", headers=auth_headers).json()["items"]
    assert expenses == []


def test_rule_for_other_fuel_type_returns_400(client, auth_headers, admin_headers, vehicle):
    rule_id = client.post("/api/maintenance-rules", json={
        "category": "engine", "ruleName": "Diesel filter", "intervalKm": 30000, "fuelTypes": ["diesel"],
    }, headers=admin_headers).json()["id"]

    response = create_record(client, auth_headers, vehicle["id"], ruleId=rule_id)

    assert response.status_code == 400


def test_foreign_user_cannot_read_record(client, auth_headers, register_user, vehicle):
    record_id = create_record(client, auth_headers, vehicle["id"]).json()["id"]
    other_headers = register_user(username="maria")

    response = client.get(f"/api/maintenance-records/{record_id}", headers=other_headers)

    assert response.status_code == 403
