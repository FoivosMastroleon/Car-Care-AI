import pytest

COMBUSTION = ["petrol", "diesel", "hybrid", "lpg"]


def add_vehicle(client, headers, fuel, plate):
    response = client.post("/api/vehicles", json={
        "make": "Test", "model": fuel, "year": 2020, "fuelType": fuel, "licensePlate": plate, "mileage": 10000,
    }, headers=headers)
    assert response.status_code == 200
    return response.json()


def rule_names(client, headers, vehicle_id):
    rules = client.get(f"/api/vehicles/{vehicle_id}/maintenance-rules", headers=headers).json()
    return {rule["ruleName"] for rule in rules}


def add_system_rule(client, admin_headers, name, fuel_types=None):
    body = {"category": "engine", "ruleName": name, "intervalKm": 10000}
    if fuel_types is not None:
        body["fuelTypes"] = fuel_types
    response = client.post("/api/maintenance-rules", json=body, headers=admin_headers)
    assert response.status_code == 200
    return response.json()


def test_rule_for_several_fuels_applies_to_each_of_them(client, auth_headers, admin_headers):
    add_system_rule(client, admin_headers, "Oil Change", COMBUSTION)
    petrol = add_vehicle(client, auth_headers, "petrol", "P-1")
    diesel = add_vehicle(client, auth_headers, "diesel", "D-1")
    electric = add_vehicle(client, auth_headers, "electric", "E-1")

    assert "Oil Change" in rule_names(client, auth_headers, petrol["id"])
    assert "Oil Change" in rule_names(client, auth_headers, diesel["id"])
    assert "Oil Change" not in rule_names(client, auth_headers, electric["id"])


def test_rule_without_fuel_types_applies_to_every_fuel(client, auth_headers, admin_headers):
    add_system_rule(client, admin_headers, "Tyre check")
    electric = add_vehicle(client, auth_headers, "electric", "E-1")

    assert "Tyre check" in rule_names(client, auth_headers, electric["id"])


@pytest.mark.parametrize("given, stored", [
    ([], None),
    (["Diesel", "petrol", "diesel", "  "], ["diesel", "petrol"]),
])
def test_fuel_types_are_cleaned_up(client, admin_headers, given, stored):
    rule = add_system_rule(client, admin_headers, "Oil Change", given)

    assert rule["fuelTypes"] == stored


def test_admin_can_change_fuel_types_of_a_default_rule(client, auth_headers, admin_headers):
    rule = add_system_rule(client, admin_headers, "Oil Change")
    electric = add_vehicle(client, auth_headers, "electric", "E-1")
    assert "Oil Change" in rule_names(client, auth_headers, electric["id"])

    response = client.patch(f"/api/maintenance-rules/{rule['id']}", json={"fuelTypes": COMBUSTION}, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["fuelTypes"] == sorted(COMBUSTION)
    assert "Oil Change" not in rule_names(client, auth_headers, electric["id"])


def test_custom_rule_ignores_fuel_types_on_create(client, auth_headers, vehicle):
    response = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "tyres", "ruleName": "Winter tyres", "intervalMonths": 12, "fuelTypes": ["diesel"],
    }, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["fuelTypes"] is None


def test_custom_rule_fuel_types_cannot_be_changed(client, auth_headers, vehicle):
    rule = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "tyres", "ruleName": "Winter tyres", "intervalMonths": 12,
    }, headers=auth_headers).json()

    response = client.patch(f"/api/maintenance-rules/{rule['id']}", json={"fuelTypes": ["diesel"]}, headers=auth_headers)

    assert response.status_code == 400


def test_record_cannot_use_rule_for_other_fuel(client, auth_headers, admin_headers):
    rule = add_system_rule(client, admin_headers, "Oil Change", COMBUSTION)
    electric = add_vehicle(client, auth_headers, "electric", "E-1")

    response = client.post(f"/api/vehicles/{electric['id']}/maintenance-records", json={
        "ruleId": rule["id"], "title": "Oil change", "serviceDate": "2026-01-10", "mileageAtService": 5000,
    }, headers=auth_headers)

    assert response.status_code == 400
