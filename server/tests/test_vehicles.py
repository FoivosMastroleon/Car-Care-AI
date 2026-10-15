VEHICLE = {
    "make": "Toyota",
    "model": "Yaris",
    "year": 2018,
    "fuelType": "petrol",
    "licensePlate": "ABC-1234",
    "vin": "JTDKB20U793456789",
    "mileage": 85000,
}


def create_vehicle(client, headers, **overrides):
    return client.post("/api/vehicles", json={**VEHICLE, **overrides}, headers=headers)


def test_create_vehicle(client, auth_headers):
    response = create_vehicle(client, auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["licensePlate"] == VEHICLE["licensePlate"]
    assert body["mileage"] == VEHICLE["mileage"]
    assert body["photo"] is None


def test_create_vehicle_requires_auth(client):
    response = create_vehicle(client, headers={})

    assert response.status_code == 401


def test_create_vehicle_duplicate_plate_returns_409(client, auth_headers):
    create_vehicle(client, auth_headers)
    response = create_vehicle(client, auth_headers, vin="OTHERVIN123456789")

    assert response.status_code == 409


def test_list_vehicles_returns_only_own(client, auth_headers, register_user):
    other_headers = register_user(username="maria")
    create_vehicle(client, auth_headers)
    create_vehicle(client, other_headers, licensePlate="XYZ-9999", vin="OTHERVIN123456789")

    response = client.get("/api/vehicles", headers=auth_headers)

    assert response.status_code == 200
    plates = [v["licensePlate"] for v in response.json()]
    assert plates == [VEHICLE["licensePlate"]]


def test_get_foreign_vehicle_returns_403(client, auth_headers, register_user):
    vehicle_id = create_vehicle(client, auth_headers).json()["id"]
    other_headers = register_user(username="maria")

    response = client.get(f"/api/vehicles/{vehicle_id}", headers=other_headers)

    assert response.status_code == 403


def test_admin_can_get_any_vehicle(client, auth_headers, admin_headers):
    vehicle_id = create_vehicle(client, auth_headers).json()["id"]

    response = client.get(f"/api/vehicles/{vehicle_id}", headers=admin_headers)

    assert response.status_code == 200


def test_update_vehicle_mileage(client, auth_headers):
    vehicle_id = create_vehicle(client, auth_headers).json()["id"]

    response = client.patch(f"/api/vehicles/{vehicle_id}", json={"mileage": 90000}, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["mileage"] == 90000
    assert response.json()["make"] == VEHICLE["make"]


def test_delete_vehicle(client, auth_headers):
    vehicle_id = create_vehicle(client, auth_headers).json()["id"]

    response = client.delete(f"/api/vehicles/{vehicle_id}", headers=auth_headers)
    assert response.status_code == 200

    response = client.get(f"/api/vehicles/{vehicle_id}", headers=auth_headers)
    assert response.status_code == 404


# --- Optional VIN ---

def test_create_vehicle_without_vin(client, auth_headers):
    body = {key: value for key, value in VEHICLE.items() if key != "vin"}

    response = client.post("/api/vehicles", json=body, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["vin"] is None


def test_empty_vin_is_stored_as_none(client, auth_headers):
    response = create_vehicle(client, auth_headers, vin="   ")

    assert response.status_code == 200
    assert response.json()["vin"] is None


def test_many_vehicles_can_have_no_vin(client, auth_headers):
    create_vehicle(client, auth_headers, vin="")

    response = create_vehicle(client, auth_headers, vin="", licensePlate="XYZ-9999")

    assert response.status_code == 200


def test_vin_is_stored_in_capitals(client, auth_headers):
    response = create_vehicle(client, auth_headers, vin="jtdkb20u793456789")

    assert response.json()["vin"] == "JTDKB20U793456789"


def test_vin_of_wrong_length_returns_422(client, auth_headers):
    assert create_vehicle(client, auth_headers, vin="12345").status_code == 422


def test_duplicate_vin_still_returns_409(client, auth_headers):
    create_vehicle(client, auth_headers)

    response = create_vehicle(client, auth_headers, licensePlate="XYZ-9999")

    assert response.status_code == 409


def test_vin_can_be_added_and_removed_later(client, auth_headers):
    vehicle_id = create_vehicle(client, auth_headers, vin="").json()["id"]
    url = f"/api/vehicles/{vehicle_id}"

    added = client.patch(url, json={"vin": "JTDKB20U793456789"}, headers=auth_headers).json()
    removed = client.patch(url, json={"vin": ""}, headers=auth_headers).json()

    assert added["vin"] == "JTDKB20U793456789"
    assert removed["vin"] is None
