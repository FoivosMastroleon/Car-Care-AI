from uuid import UUID

import pytest

from src.config import settings
from src.utils import gemini_client
from src.utils.app_error import ServiceUnavailableError

FAKE_REPLY = "Change the oil every 10000 km."


@pytest.fixture(autouse=True)
def fake_gemini(monkeypatch):
    calls = []

    def fake_generate_reply(system_instruction, history):
        calls.append({"system_instruction": system_instruction, "history": history})
        return FAKE_REPLY

    monkeypatch.setattr(gemini_client, "generate_reply", fake_generate_reply)
    return calls


def start_conversation(client, headers, message="When should I change the oil?", vehicle_id=None):
    body = {"message": message}
    if vehicle_id:
        body["vehicleId"] = vehicle_id
    return client.post("/api/assistant/conversations", json=body, headers=headers)


def send_message(client, headers, conversation_id, message):
    return client.post(f"/api/assistant/conversations/{conversation_id}/messages", json={"message": message}, headers=headers)


def test_start_conversation_saves_both_messages(client, auth_headers):
    response = start_conversation(client, auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "When should I change the oil?"
    assert [m["role"] for m in body["messages"]] == ["user", "assistant"]
    assert body["messages"][1]["content"] == FAKE_REPLY


def test_long_message_gets_short_title(client, auth_headers):
    message = "My car makes a strange noise " * 10

    title = start_conversation(client, auth_headers, message=message).json()["title"]

    assert len(title) <= 63
    assert title.endswith("...")


def test_vehicle_data_is_sent_to_the_model(client, auth_headers, vehicle, fake_gemini):
    start_conversation(client, auth_headers, vehicle_id=vehicle["id"])

    instruction = fake_gemini[0]["system_instruction"]
    assert "2018 Toyota Yaris" in instruction
    assert "85000 km" in instruction


def test_no_vehicle_means_general_advice(client, auth_headers, fake_gemini):
    start_conversation(client, auth_headers)

    assert "has not selected a vehicle" in fake_gemini[0]["system_instruction"]


def test_follow_up_sends_history(client, auth_headers, fake_gemini):
    conversation_id = start_conversation(client, auth_headers).json()["id"]

    response = send_message(client, auth_headers, conversation_id, "And the oil filter?")

    assert response.status_code == 200
    assert response.json()["assistantMessage"]["content"] == FAKE_REPLY
    history = fake_gemini[1]["history"]
    assert [m.content for m in history] == ["When should I change the oil?", FAKE_REPLY, "And the oil filter?"]


def test_cannot_start_conversation_about_foreign_vehicle(client, register_user, vehicle):
    other_headers = register_user(username="maria")

    response = start_conversation(client, other_headers, vehicle_id=vehicle["id"])

    assert response.status_code == 403


def test_foreign_conversation_returns_404_even_for_admin(client, auth_headers, admin_headers):
    conversation_id = start_conversation(client, auth_headers).json()["id"]

    response = client.get(f"/api/assistant/conversations/{conversation_id}", headers=admin_headers)

    assert response.status_code == 404


def test_daily_limit_returns_429(client, auth_headers, monkeypatch):
    monkeypatch.setattr(settings, "AI_DAILY_MESSAGE_LIMIT", 2)
    conversation_id = start_conversation(client, auth_headers).json()["id"]
    assert send_message(client, auth_headers, conversation_id, "Second").status_code == 200

    response = send_message(client, auth_headers, conversation_id, "Third")

    assert response.status_code == 429


def test_gemini_failure_returns_503_and_saves_nothing(client, auth_headers, monkeypatch):
    def broken_generate_reply(system_instruction, history):
        raise ServiceUnavailableError("The AI assistant is currently unavailable")

    monkeypatch.setattr(gemini_client, "generate_reply", broken_generate_reply)

    response = start_conversation(client, auth_headers)

    assert response.status_code == 503
    assert client.get("/api/assistant/conversations", headers=auth_headers).json()["items"] == []


def test_list_conversations_filters_by_vehicle(client, auth_headers, vehicle):
    start_conversation(client, auth_headers, vehicle_id=vehicle["id"])
    start_conversation(client, auth_headers, message="General question")

    all_conversations = client.get("/api/assistant/conversations", headers=auth_headers).json()["items"]
    vehicle_conversations = client.get("/api/assistant/conversations", params={"vehicleId": vehicle["id"]}, headers=auth_headers).json()["items"]

    assert len(all_conversations) == 2
    assert len(vehicle_conversations) == 1


def test_delete_conversation(client, auth_headers):
    conversation_id = start_conversation(client, auth_headers).json()["id"]

    assert client.delete(f"/api/assistant/conversations/{conversation_id}", headers=auth_headers).status_code == 200
    assert client.get(f"/api/assistant/conversations/{conversation_id}", headers=auth_headers).status_code == 404


# --- Privacy: retention and deleting all history ---

def test_old_conversations_are_deleted_with_their_messages(client, db_session, auth_headers):
    from datetime import datetime, timedelta, timezone
    from src.models.conversation import ChatMessage, Conversation

    old_id = start_conversation(client, auth_headers, message="Old question").json()["id"]
    recent_id = start_conversation(client, auth_headers, message="Recent question").json()["id"]
    old = db_session.get(Conversation, UUID(old_id))
    old.updated_at = datetime.now(timezone.utc) - timedelta(days=settings.CHAT_RETENTION_DAYS + 1)
    db_session.commit()

    listed = client.get("/api/assistant/conversations", headers=auth_headers).json()["items"]

    assert [c["id"] for c in listed] == [recent_id]
    assert db_session.query(ChatMessage).filter(ChatMessage.conversation_id == UUID(old_id)).count() == 0


def test_delete_all_conversations_removes_only_mine(client, auth_headers, register_user):
    other_headers = register_user(username="maria")
    start_conversation(client, auth_headers)
    start_conversation(client, auth_headers, message="Second")
    start_conversation(client, other_headers)

    response = client.delete("/api/assistant/conversations", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["deleted"] == 2
    assert client.get("/api/assistant/conversations", headers=auth_headers).json()["total"] == 0
    assert client.get("/api/assistant/conversations", headers=other_headers).json()["total"] == 1


# --- Encryption at rest ---

def test_chat_is_encrypted_in_the_database(client, db_session, auth_headers):
    from sqlalchemy import text

    secret = "My plate is XYZ-1234 and I live on Main Street"
    start_conversation(client, auth_headers, message=secret)

    stored_titles = [row[0] for row in db_session.execute(text("SELECT title FROM conversations"))]
    stored_messages = [row[0] for row in db_session.execute(text("SELECT content FROM chat_messages"))]

    assert all("XYZ-1234" not in value for value in stored_titles + stored_messages)
    assert all(FAKE_REPLY not in value for value in stored_messages)


def test_encrypted_chat_reads_back_as_plain_text(client, auth_headers):
    conversation_id = start_conversation(client, auth_headers, message="When should I change the oil?").json()["id"]

    body = client.get(f"/api/assistant/conversations/{conversation_id}", headers=auth_headers).json()

    assert body["title"] == "When should I change the oil?"
    assert [m["content"] for m in body["messages"]] == ["When should I change the oil?", FAKE_REPLY]
