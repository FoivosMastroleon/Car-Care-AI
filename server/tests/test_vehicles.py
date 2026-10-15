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
