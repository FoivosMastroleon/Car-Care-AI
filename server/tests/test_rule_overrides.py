from datetime import date

import pytest

from src.models.rule_override import VehicleRuleOverride

# Vehicle from the fixture: petrol, 85000 km. Default rule: every 10000 km, no months.


@pytest.fixture
def default_rule(client, admin_headers):
    response = client.post("/api/maintenance-rules", json={
        "category": "engine", "ruleName": "Oil Change", "intervalKm": 10000,
    }, headers=admin_headers)
    assert response.status_code == 200
    return response.json()


def override_url(vehicle_id, rule_id):
    return f"/api/vehicles/{vehicle_id}/maintenance-rules/{rule_id}/override"


def customize(client, headers, vehicle_id, rule_id, **intervals):
    return client.put(override_url(vehicle_id, rule_id), json=intervals or {"intervalKm": 5000}, headers=headers)


def vehicle_rule(client, headers, vehicle_id, rule_id):
    rules = client.get(f"/api/vehicles/{vehicle_id}/maintenance-rules", headers=headers).json()
    return next(rule for rule in rules if rule["id"] == rule_id)


def rule_status(client, headers, vehicle_id, rule_id):
    statuses = client.get(f"/api/vehicles/{vehicle_id}/maintenance-status", headers=headers).json()
    return next(status for status in statuses if status["ruleId"] == rule_id)


def log_service(client, headers, vehicle_id, rule_id, mileage):
    response = client.post(f"/api/vehicles/{vehicle_id}/maintenance-records", json={
        "ruleId": rule_id, "title": "Oil change", "serviceDate": date.today().isoformat(), "mileageAtService": mileage,
    }, headers=headers)
    assert response.status_code == 200


# --- Customize and reset ---

def test_default_rule_is_not_customized(client, auth_headers, vehicle, default_rule):
    rule = vehicle_rule(client, auth_headers, vehicle["id"], default_rule["id"])

    assert rule["isCustomized"] is False
    assert rule["intervalKm"] == 10000
    assert rule["defaultIntervalKm"] == 10000


def test_customize_changes_intervals_for_the_vehicle(client, auth_headers, vehicle, default_rule):
    response = customize(client, auth_headers, vehicle["id"], default_rule["id"], intervalKm=5000, intervalMonths=4)

    assert response.status_code == 200
    body = response.json()
    assert body["isCustomized"] is True
    assert body["intervalKm"] == 5000
    assert body["intervalMonths"] == 4
    assert body["defaultIntervalKm"] == 10000
    assert body["defaultIntervalMonths"] is None
    assert vehicle_rule(client, auth_headers, vehicle["id"], default_rule["id"])["intervalKm"] == 5000


def test_customize_again_replaces_the_override(client, db_session, auth_headers, vehicle, default_rule):
    customize(client, auth_headers, vehicle["id"], default_rule["id"], intervalKm=5000)
    customize(client, auth_headers, vehicle["id"], default_rule["id"], intervalKm=7000)

    assert vehicle_rule(client, auth_headers, vehicle["id"], default_rule["id"])["intervalKm"] == 7000
    assert db_session.query(VehicleRuleOverride).count() == 1


def test_reset_brings_back_the_default(client, auth_headers, vehicle, default_rule):
    customize(client, auth_headers, vehicle["id"], default_rule["id"])

    response = client.delete(override_url(vehicle["id"], default_rule["id"]), headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["isCustomized"] is False
    assert vehicle_rule(client, auth_headers, vehicle["id"], default_rule["id"])["intervalKm"] == 10000


def test_reset_when_not_customized_returns_404(client, auth_headers, vehicle, default_rule):
    response = client.delete(override_url(vehicle["id"], default_rule["id"]), headers=auth_headers)

    assert response.status_code == 404


def test_customizing_one_vehicle_leaves_others_on_default(client, auth_headers, vehicle, default_rule):
    other = client.post("/api/vehicles", json={
        "make": "Honda", "model": "Jazz", "year": 2015, "fuelType": "petrol",
        "licensePlate": "XYZ-9999", "vin": "OTHERVIN123456789", "mileage": 120000,
    }, headers=auth_headers).json()

    customize(client, auth_headers, vehicle["id"], default_rule["id"], intervalKm=5000)

    assert vehicle_rule(client, auth_headers, other["id"], default_rule["id"])["intervalKm"] == 10000


# --- What can be customized, and by whom ---

def test_custom_rule_cannot_be_customized(client, auth_headers, vehicle):
    rule = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "tyres", "ruleName": "Winter tyres", "intervalMonths": 12,
    }, headers=auth_headers).json()

    assert customize(client, auth_headers, vehicle["id"], rule["id"]).status_code == 400


def test_rule_for_other_fuel_cannot_be_customized(client, auth_headers, admin_headers, vehicle):
    diesel_rule = client.post("/api/maintenance-rules", json={
        "category": "engine", "ruleName": "DPF cleaning", "intervalKm": 60000, "fuelTypes": ["diesel"],
    }, headers=admin_headers).json()

    assert customize(client, auth_headers, vehicle["id"], diesel_rule["id"]).status_code == 400


def test_unknown_rule_returns_404(client, auth_headers, vehicle):
    response = customize(client, auth_headers, vehicle["id"], "00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404


def test_foreign_user_cannot_customize(client, register_user, vehicle, default_rule):
    other_headers = register_user(username="maria")

    assert customize(client, other_headers, vehicle["id"], default_rule["id"]).status_code == 403


def test_admin_can_customize_any_vehicle(client, admin_headers, vehicle, default_rule):
    assert customize(client, admin_headers, vehicle["id"], default_rule["id"]).status_code == 200


@pytest.mark.parametrize("body", [{}, {"intervalKm": 0}, {"intervalMonths": -1}])
def test_invalid_intervals_return_422(client, auth_headers, vehicle, default_rule, body):
    response = client.put(override_url(vehicle["id"], default_rule["id"]), json=body, headers=auth_headers)

    assert response.status_code == 422


# --- The override drives status and reminders ---

def test_status_uses_the_customized_interval(client, auth_headers, vehicle, default_rule):
    log_service(client, auth_headers, vehicle["id"], default_rule["id"], 75400)
    assert rule_status(client, auth_headers, vehicle["id"], default_rule["id"])["status"] == "due_soon"

    customize(client, auth_headers, vehicle["id"], default_rule["id"], intervalKm=20000)

    status = rule_status(client, auth_headers, vehicle["id"], default_rule["id"])
    assert status["status"] == "ok"
    assert status["remainingKm"] == 10400
    assert status["isCustomized"] is True
    assert status["scope"] == "system"


def test_reminder_follows_the_customized_interval(client, auth_headers, vehicle, default_rule):
    log_service(client, auth_headers, vehicle["id"], default_rule["id"], 75400)
    reminders_url = f"/api/vehicles/{vehicle['id']}/reminders"
    assert len(client.get(reminders_url, headers=auth_headers).json()) == 1

    customize(client, auth_headers, vehicle["id"], default_rule["id"], intervalKm=20000)

    assert client.get(reminders_url, headers=auth_headers).json() == []


# --- No more duplicate names ---

def test_custom_rule_with_default_name_returns_409(client, auth_headers, vehicle, default_rule):
    response = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "engine", "ruleName": "  oil change ", "intervalKm": 500,
    }, headers=auth_headers)

    assert response.status_code == 409
    assert "Customize its interval instead" in response.json()["detail"]


def test_name_of_rule_for_other_fuel_is_allowed(client, auth_headers, admin_headers, vehicle):
    client.post("/api/maintenance-rules", json={
        "category": "engine", "ruleName": "DPF cleaning", "intervalKm": 60000, "fuelTypes": ["diesel"],
    }, headers=admin_headers)

    response = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "engine", "ruleName": "DPF cleaning", "intervalKm": 50000,
    }, headers=auth_headers)

    assert response.status_code == 200


def test_renaming_custom_rule_to_default_name_returns_409(client, auth_headers, vehicle, default_rule):
    rule = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "engine", "ruleName": "My oil", "intervalKm": 500,
    }, headers=auth_headers).json()

    response = client.patch(f"/api/maintenance-rules/{rule['id']}", json={"ruleName": "Oil Change"}, headers=auth_headers)

    assert response.status_code == 409


# --- Cleanup ---

def test_deleting_the_default_rule_deletes_its_overrides(client, db_session, auth_headers, admin_headers, vehicle, default_rule):
    customize(client, auth_headers, vehicle["id"], default_rule["id"])

    assert client.delete(f"/api/maintenance-rules/{default_rule['id']}", headers=admin_headers).status_code == 200

    assert db_session.query(VehicleRuleOverride).count() == 0


def test_deleting_the_vehicle_deletes_its_overrides(client, db_session, auth_headers, vehicle, default_rule):
    customize(client, auth_headers, vehicle["id"], default_rule["id"])

    assert client.delete(f"/api/vehicles/{vehicle['id']}", headers=auth_headers).status_code == 200

    assert db_session.query(VehicleRuleOverride).count() == 0
