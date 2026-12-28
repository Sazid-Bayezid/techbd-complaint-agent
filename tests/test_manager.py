import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import api, db, pipeline
from app.schemas import Category, Language, Priority, Triage


def billing_triage(message):
    return Triage(
        category=Category.BILLING,
        priority=Priority.MEDIUM,
        language=Language.ENGLISH,
        location=None,
        summary="Charged twice.",
    )


def fake_draft(message, customer_name, language):
    return "Sorry for the trouble. Our Billing team is checking your charge."


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(pipeline, "triage", billing_triage)
    monkeypatch.setattr(pipeline, "draft_reply", fake_draft)
    with TestClient(api.app) as c:
        yield c


def new_ticket(client):
    response = client.post("/api/tickets", json={"phone": "01711000001", "message": "charged twice"})
    return response.json()


def lookup(client, ticket_id):
    return client.get(f"/api/tickets/{ticket_id}", params={"phone": "01711000001"}).json()


def test_billing_ticket_waits_with_a_draft_the_customer_cannot_see(client):
    ticket = new_ticket(client)
    assert ticket["status"] == "pending_approval"
    assert "draft" not in ticket
    assert "Billing team will respond" in ticket["reply"]

    pending = client.get("/api/manager/pending").json()
    assert [t["ticket_id"] for t in pending] == [ticket["ticket_id"]]
    assert pending[0]["draft"].startswith("Sorry for the trouble")


def test_approved_reply_reaches_the_customer(client):
    ticket = new_ticket(client)
    response = client.post(
        f"/api/manager/tickets/{ticket['ticket_id']}/approve", json={"reply": "Edited by the manager."}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "answered"
    assert lookup(client, ticket["ticket_id"])["reply"] == "Edited by the manager."
    assert client.get("/api/manager/pending").json() == []


def test_ticket_cannot_be_approved_twice(client):
    ticket = new_ticket(client)
    url = f"/api/manager/tickets/{ticket['ticket_id']}/approve"
    assert client.post(url, json={"reply": "First."}).status_code == 200
    assert client.post(url, json={"reply": "Second."}).status_code == 409
    assert lookup(client, ticket["ticket_id"])["reply"] == "First."


def test_rejected_draft_is_never_sent(client):
    ticket = new_ticket(client)
    response = client.post(f"/api/manager/tickets/{ticket['ticket_id']}/reject")
    assert response.status_code == 200
    assert response.json()["status"] == "open"
    assert lookup(client, ticket["ticket_id"])["reply"] == ticket["reply"]


def test_empty_approved_reply_is_refused(client):
    ticket = new_ticket(client)
    response = client.post(f"/api/manager/tickets/{ticket['ticket_id']}/approve", json={"reply": "  "})
    assert response.status_code == 422


def test_unknown_ticket_gives_404(client):
    assert client.post("/api/manager/tickets/W-NOPE/reject").status_code == 404


def test_stats_count_tickets(client):
    new_ticket(client)
    new_ticket(client)
    stats = client.get("/api/manager/stats").json()
    assert stats["by_status"] == {"pending_approval": 2}
    assert stats["by_category"] == {"BILLING": 2}


def test_old_database_gets_the_new_columns(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.execute("CREATE TABLE tickets (ticket_id TEXT PRIMARY KEY, status TEXT)")
    old.close()

    monkeypatch.setattr(db, "DB_PATH", str(path))
    conn = db.connect()
    db.init_db(conn)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(tickets)")}
    conn.close()
    assert {"draft", "reviewed_at"} <= columns