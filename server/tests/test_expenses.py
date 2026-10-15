EXPENSE = {"category": "fuel", "amount": "60.00", "date": "2026-02-01", "description": "Full tank"}


def expenses_url(vehicle_id):
    return f"/api/vehicles/{vehicle_id}/expenses"


def create_expense(client, headers, vehicle_id, **overrides):
    return client.post(expenses_url(vehicle_id), json={**EXPENSE, **overrides}, headers=headers)


def test_create_expense(client, auth_headers, vehicle):
    response = create_expense(client, auth_headers, vehicle["id"])

    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "fuel"
    assert float(body["amount"]) == 60.00
    assert body["createdFromRecord"] is False


def test_zero_amount_returns_422(client, auth_headers, vehicle):
    response = create_expense(client, auth_headers, vehicle["id"], amount="0")

    assert response.status_code == 422


def test_unknown_category_returns_422(client, auth_headers, vehicle):
    response = create_expense(client, auth_headers, vehicle["id"], category="pizza")

    assert response.status_code == 422


def test_foreign_user_cannot_list_expenses(client, register_user, vehicle):
    other_headers = register_user(username="maria")

    response = client.get(expenses_url(vehicle["id"]), headers=other_headers)

    assert response.status_code == 403


def test_expense_under_wrong_vehicle_returns_404(client, auth_headers, vehicle):
    expense_id = create_expense(client, auth_headers, vehicle["id"]).json()["id"]
    second_vehicle = client.post("/api/vehicles", json={
        "make": "Honda", "model": "Jazz", "year": 2015, "fuelType": "petrol",
        "licensePlate": "XYZ-9999", "vin": "OTHERVIN123456789", "mileage": 120000,
    }, headers=auth_headers).json()

    response = client.get(f"{expenses_url(second_vehicle['id'])}/{expense_id}", headers=auth_headers)

    assert response.status_code == 404


def test_link_record_of_other_vehicle_returns_400(client, auth_headers, vehicle):
    second_vehicle = client.post("/api/vehicles", json={
        "make": "Honda", "model": "Jazz", "year": 2015, "fuelType": "petrol",
        "licensePlate": "XYZ-9999", "vin": "OTHERVIN123456789", "mileage": 120000,
    }, headers=auth_headers).json()
    record_id = client.post(f"/api/vehicles/{second_vehicle['id']}/maintenance-records", json={
        "title": "Oil change", "serviceDate": "2026-01-10", "mileageAtService": 110000,
    }, headers=auth_headers).json()["id"]

    response = create_expense(client, auth_headers, vehicle["id"], maintenanceRecordId=record_id)

    assert response.status_code == 400


def test_update_expense_amount(client, auth_headers, vehicle):
    expense_id = create_expense(client, auth_headers, vehicle["id"]).json()["id"]

    response = client.patch(f"{expenses_url(vehicle['id'])}/{expense_id}", json={"amount": "75.25"}, headers=auth_headers)

    assert response.status_code == 200
    assert float(response.json()["amount"]) == 75.25
    assert response.json()["category"] == "fuel"


def test_update_with_null_amount_returns_422(client, auth_headers, vehicle):
    expense_id = create_expense(client, auth_headers, vehicle["id"]).json()["id"]

    response = client.patch(f"{expenses_url(vehicle['id'])}/{expense_id}", json={"amount": None}, headers=auth_headers)

    assert response.status_code == 422


def test_delete_expense(client, auth_headers, vehicle):
    expense_id = create_expense(client, auth_headers, vehicle["id"]).json()["id"]

    response = client.delete(f"{expenses_url(vehicle['id'])}/{expense_id}", headers=auth_headers)
    assert response.status_code == 200

    assert client.get(expenses_url(vehicle["id"]), headers=auth_headers).json()["items"] == []


def test_admin_can_list_any_expenses(client, auth_headers, admin_headers, vehicle):
    create_expense(client, auth_headers, vehicle["id"])

    response = client.get(expenses_url(vehicle["id"]), headers=admin_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
