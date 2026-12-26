import pytest
from fastapi.testclient import TestClient

from app import api, db, pipeline
from app.schemas import Category, Language, Priority, Triage


def fake_triage(message):
    return Triage(
        category=Category.NETWORK,
        priority=Priority.HIGH,
        language=Language.ENGLISH,
        location="Uttara",
        summary="No signal in Uttara.",
    )


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(pipeline, "triage", fake_triage)
    with TestClient(api.app) as c:
        yield c


def test_new_ticket_is_routed_and_can_be_looked_up(client):
    response = client.post("/api/tickets", json={"phone": "01611000005", "message": "no signal in Uttara"})
    assert response.status_code == 200
    ticket = response.json()
    assert ticket["status"] == "open"
    assert ticket["team"] == "Network Operations"
    assert "Uttara" in ticket["reply"]

    lookup = client.get(f"/api/tickets/{ticket['ticket_id']}", params={"phone": "01611000005"})
    assert lookup.status_code == 200
    assert lookup.json()["ticket_id"] == ticket["ticket_id"]


def test_internal_fields_are_not_sent_to_customers(client):
    ticket = client.post("/api/tickets", json={"phone": "01611000005", "message": "no signal"}).json()
    assert "summary" not in ticket
    assert "priority" not in ticket


def test_ticket_is_hidden_from_other_numbers(client):
    ticket = client.post("/api/tickets", json={"phone": "01611000005", "message": "no signal"}).json()
    lookup = client.get(f"/api/tickets/{ticket['ticket_id']}", params={"phone": "01711000001"})
    assert lookup.status_code == 404


def test_blank_message_is_refused(client):
    response = client.post("/api/tickets", json={"phone": "01611000005", "message": "   "})
    assert response.status_code == 422


def test_ai_failure_gives_friendly_error(client, monkeypatch):
    def broken_triage(message):
        raise RuntimeError("Gemini is down")

    monkeypatch.setattr(pipeline, "triage", broken_triage)
    response = client.post("/api/tickets", json={"phone": "01611000005", "message": "no signal"})
    assert response.status_code == 503
    assert "try again" in response.json()["detail"]