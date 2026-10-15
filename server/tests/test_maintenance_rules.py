RULE = {"category": "engine", "ruleName": "Oil change", "intervalKm": 10000, "intervalMonths": 12}


def test_owner_cannot_create_system_rule(client, auth_headers):
    response = client.post("/api/maintenance-rules", json=RULE, headers=auth_headers)

    assert response.status_code == 403


def test_admin_creates_system_rule(client, admin_headers):
    response = client.post("/api/maintenance-rules", json=RULE, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["scope"] == "system"
    assert response.json()["vehicleId"] is None


def test_rule_without_any_interval_returns_422(client, admin_headers):
    response = client.post("/api/maintenance-rules", json={"category": "engine", "ruleName": "Oil change"}, headers=admin_headers)

    assert response.status_code == 422


def test_effective_rules_filter_by_fuel_type(client, auth_headers, admin_headers, vehicle):
    client.post("/api/maintenance-rules", json=RULE, headers=admin_headers)
    client.post("/api/maintenance-rules", json={**RULE, "ruleName": "Petrol only", "fuelType": "petrol"}, headers=admin_headers)
    client.post("/api/maintenance-rules", json={**RULE, "ruleName": "Diesel only", "fuelTypes": ["diesel"]}, headers=admin_headers)
    client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={**RULE, "ruleName": "My custom"}, headers=auth_headers)

    response = client.get(f"/api/vehicles/{vehicle['id']}/maintenance-rules", headers=auth_headers)

    assert response.status_code == 200
    names = {rule["ruleName"] for rule in response.json()}
    assert names == {"Oil change", "Petrol only", "My custom"}


def test_owner_cannot_update_system_rule(client, auth_headers, admin_headers):
    rule_id = client.post("/api/maintenance-rules", json=RULE, headers=admin_headers).json()["id"]

    response = client.patch(f"/api/maintenance-rules/{rule_id}", json={"intervalKm": 5000}, headers=auth_headers)

    assert response.status_code == 403


def test_owner_cannot_add_rule_to_foreign_vehicle(client, register_user, vehicle):
    other_headers = register_user(username="maria")

    response = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json=RULE, headers=other_headers)

    assert response.status_code == 403


def test_delete_rule_unlinks_its_records(client, auth_headers, vehicle):
    rule_id = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json=RULE, headers=auth_headers).json()["id"]
    record_id = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-records", json={
        "ruleId": rule_id,
        "title": "Oil change",
        "serviceDate": "2026-01-10",
        "mileageAtService": 80000,
    }, headers=auth_headers).json()["id"]

    response = client.delete(f"/api/maintenance-rules/{rule_id}", headers=auth_headers)
    assert response.status_code == 200

    record = client.get(f"/api/maintenance-records/{record_id}", headers=auth_headers).json()
    assert record["ruleId"] is None
