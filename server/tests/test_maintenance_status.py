from datetime import date, timedelta

from src.schemas.maintenance_status_schema import MaintenanceDueStatus
from src.services.maintenance_status_service import _add_months, _status_from_remaining

RULE = {"category": "engine", "ruleName": "Oil change", "intervalKm": 10000, "intervalMonths": 12}


def create_rule(client, headers, vehicle_id, **overrides):
    return client.post(f"/api/vehicles/{vehicle_id}/maintenance-rules", json={**RULE, **overrides}, headers=headers).json()


def create_record(client, headers, vehicle_id, rule_id, service_date, mileage):
    return client.post(f"/api/vehicles/{vehicle_id}/maintenance-records", json={
        "ruleId": rule_id,
        "title": "Oil change",
        "serviceDate": service_date.isoformat(),
        "mileageAtService": mileage,
    }, headers=headers)


def get_status(client, headers, vehicle_id):
    response = client.get(f"/api/vehicles/{vehicle_id}/maintenance-status", headers=headers)
    assert response.status_code == 200
    return response.json()[0]


# --- Pure functions: no API, no database ---

def test_add_months_simple():
    assert _add_months(date(2026, 1, 15), 6) == date(2026, 7, 15)


def test_add_months_crosses_year():
    assert _add_months(date(2026, 11, 10), 3) == date(2027, 2, 10)


def test_add_months_clamps_to_end_of_month():
    assert _add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_status_from_remaining_boundaries():
    assert _status_from_remaining(501, 500) == MaintenanceDueStatus.ok
    assert _status_from_remaining(500, 500) == MaintenanceDueStatus.due_soon
    assert _status_from_remaining(1, 500) == MaintenanceDueStatus.due_soon
    assert _status_from_remaining(0, 500) == MaintenanceDueStatus.overdue
    assert _status_from_remaining(-100, 500) == MaintenanceDueStatus.overdue


# --- Through the API (vehicle mileage is 85000) ---

def test_rule_without_records_is_no_history(client, auth_headers, vehicle):
    create_rule(client, auth_headers, vehicle["id"])

    status = get_status(client, auth_headers, vehicle["id"])

    assert status["status"] == "no_history"
    assert status["remainingKm"] is None


def test_recent_service_is_ok(client, auth_headers, vehicle):
    rule = create_rule(client, auth_headers, vehicle["id"])
    create_record(client, auth_headers, vehicle["id"], rule["id"], date.today(), 84000)

    status = get_status(client, auth_headers, vehicle["id"])

    assert status["status"] == "ok"
    assert status["remainingKm"] == 9000


def test_close_to_km_limit_is_due_soon(client, auth_headers, vehicle):
    rule = create_rule(client, auth_headers, vehicle["id"])
    create_record(client, auth_headers, vehicle["id"], rule["id"], date.today(), 75400)

    status = get_status(client, auth_headers, vehicle["id"])

    assert status["status"] == "due_soon"
    assert status["remainingKm"] == 400


def test_past_km_limit_is_overdue(client, auth_headers, vehicle):
    rule = create_rule(client, auth_headers, vehicle["id"])
    create_record(client, auth_headers, vehicle["id"], rule["id"], date.today(), 70000)

    status = get_status(client, auth_headers, vehicle["id"])

    assert status["status"] == "overdue"
    assert status["remainingKm"] == -5000


def test_worst_of_km_and_date_wins(client, auth_headers, vehicle):
    rule = create_rule(client, auth_headers, vehicle["id"])
    thirteen_months_ago = date.today() - timedelta(days=396)
    create_record(client, auth_headers, vehicle["id"], rule["id"], thirteen_months_ago, 84000)

    status = get_status(client, auth_headers, vehicle["id"])

    assert status["remainingKm"] == 9000
    assert status["remainingDays"] < 0
    assert status["status"] == "overdue"


def test_foreign_user_cannot_see_status(client, register_user, vehicle):
    other_headers = register_user(username="maria")

    response = client.get(f"/api/vehicles/{vehicle['id']}/maintenance-status", headers=other_headers)

    assert response.status_code == 403
