from datetime import date

import pytest

# Vehicle starts at 85000 km. Rule: every 10000 km (no months, so dates never interfere).
# A record at 75400 km leaves 400 km -> due_soon.


@pytest.fixture
def due_soon_rule(client, auth_headers, vehicle):
    rule = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "engine", "ruleName": "Oil change", "intervalKm": 10000,
    }, headers=auth_headers).json()
    add_record(client, auth_headers, vehicle["id"], rule["id"], 75400)
    return rule


def add_record(client, headers, vehicle_id, rule_id, mileage):
    response = client.post(f"/api/vehicles/{vehicle_id}/maintenance-records", json={
        "ruleId": rule_id,
        "title": "Oil change",
        "serviceDate": date.today().isoformat(),
        "mileageAtService": mileage,
    }, headers=headers)
    assert response.status_code == 200
    return response.json()


def set_mileage(client, headers, vehicle_id, mileage):
    client.patch(f"/api/vehicles/{vehicle_id}", json={"mileage": mileage}, headers=headers)


def get_reminders(client, headers, vehicle_id, include_dismissed=False):
    params = {"includeDismissed": "true"} if include_dismissed else {}
    response = client.get(f"/api/vehicles/{vehicle_id}/reminders", params=params, headers=headers)
    assert response.status_code == 200
    return response.json()


def dismiss(client, headers, vehicle_id, reminder_id):
    return client.patch(f"/api/vehicles/{vehicle_id}/reminders/{reminder_id}/dismiss", headers=headers)


def test_no_reminder_when_everything_is_ok(client, auth_headers, vehicle):
    rule = client.post(f"/api/vehicles/{vehicle['id']}/maintenance-rules", json={
        "category": "engine", "ruleName": "Oil change", "intervalKm": 10000,
    }, headers=auth_headers).json()
    add_record(client, auth_headers, vehicle["id"], rule["id"], 84000)

    assert get_reminders(client, auth_headers, vehicle["id"]) == []


def test_due_soon_creates_reminder(client, auth_headers, vehicle, due_soon_rule):
    reminders = get_reminders(client, auth_headers, vehicle["id"])

    assert len(reminders) == 1
    assert reminders[0]["status"] == "due_soon"
    assert reminders[0]["maintenanceRuleId"] == due_soon_rule["id"]


def test_sync_does_not_duplicate_reminders(client, auth_headers, vehicle, due_soon_rule):
    get_reminders(client, auth_headers, vehicle["id"])
    reminders = get_reminders(client, auth_headers, vehicle["id"])

    assert len(reminders) == 1


def test_escalation_updates_active_reminder(client, auth_headers, vehicle, due_soon_rule):
    first = get_reminders(client, auth_headers, vehicle["id"])[0]
    set_mileage(client, auth_headers, vehicle["id"], 86000)

    reminders = get_reminders(client, auth_headers, vehicle["id"])

    assert len(reminders) == 1
    assert reminders[0]["id"] == first["id"]
    assert reminders[0]["status"] == "overdue"


def test_dismiss_hides_reminder(client, auth_headers, vehicle, due_soon_rule):
    reminder = get_reminders(client, auth_headers, vehicle["id"])[0]

    response = dismiss(client, auth_headers, vehicle["id"], reminder["id"])
    assert response.status_code == 200
    assert response.json()["dismissedByUser"] is True

    assert get_reminders(client, auth_headers, vehicle["id"]) == []
    assert len(get_reminders(client, auth_headers, vehicle["id"], include_dismissed=True)) == 1


def test_dismiss_twice_returns_400(client, auth_headers, vehicle, due_soon_rule):
    reminder = get_reminders(client, auth_headers, vehicle["id"])[0]
    dismiss(client, auth_headers, vehicle["id"], reminder["id"])

    response = dismiss(client, auth_headers, vehicle["id"], reminder["id"])

    assert response.status_code == 400


def test_dismissed_reminder_stays_dismissed_in_same_cycle(client, auth_headers, vehicle, due_soon_rule):
    reminder = get_reminders(client, auth_headers, vehicle["id"])[0]
    dismiss(client, auth_headers, vehicle["id"], reminder["id"])
    set_mileage(client, auth_headers, vehicle["id"], 85100)

    assert get_reminders(client, auth_headers, vehicle["id"]) == []


def test_escalation_after_dismiss_creates_new_reminder(client, auth_headers, vehicle, due_soon_rule):
    reminder = get_reminders(client, auth_headers, vehicle["id"])[0]
    dismiss(client, auth_headers, vehicle["id"], reminder["id"])
    set_mileage(client, auth_headers, vehicle["id"], 86000)

    reminders = get_reminders(client, auth_headers, vehicle["id"])

    assert len(reminders) == 1
    assert reminders[0]["id"] != reminder["id"]
    assert reminders[0]["status"] == "overdue"


def test_new_service_auto_dismisses_reminder(client, auth_headers, vehicle, due_soon_rule):
    get_reminders(client, auth_headers, vehicle["id"])
    add_record(client, auth_headers, vehicle["id"], due_soon_rule["id"], 85000)

    assert get_reminders(client, auth_headers, vehicle["id"]) == []
    dismissed = get_reminders(client, auth_headers, vehicle["id"], include_dismissed=True)
    assert dismissed[0]["dismissed"] is True
    assert dismissed[0]["dismissedByUser"] is False


def test_new_cycle_creates_new_reminder(client, auth_headers, vehicle, due_soon_rule):
    old = get_reminders(client, auth_headers, vehicle["id"])[0]
    new_record = add_record(client, auth_headers, vehicle["id"], due_soon_rule["id"], 85000)
    get_reminders(client, auth_headers, vehicle["id"])
    set_mileage(client, auth_headers, vehicle["id"], 94700)

    reminders = get_reminders(client, auth_headers, vehicle["id"])

    assert len(reminders) == 1
    assert reminders[0]["id"] != old["id"]
    assert reminders[0]["baselineRecordId"] == new_record["id"]


def test_foreign_user_cannot_see_reminders(client, register_user, vehicle):
    other_headers = register_user(username="maria")

    response = client.get(f"/api/vehicles/{vehicle['id']}/reminders", headers=other_headers)

    assert response.status_code == 403
