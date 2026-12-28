import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from app import db
from app.pipeline import process_ticket

log = logging.getLogger(__name__)


class TicketIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    phone: str = Field(min_length=1, max_length=20)
    message: str = Field(min_length=1, max_length=1000)


class TicketOut(BaseModel):
    ticket_id: str
    status: str
    team: str | None
    sla_due: str | None
    reply: str


@asynccontextmanager
async def lifespan(app):
    conn = db.connect()
    db.init_db(conn)
    conn.close()
    yield


app = FastAPI(title="TechBD Support API", lifespan=lifespan)


@app.post("/api/tickets", response_model=TicketOut)
def create_ticket(body: TicketIn):
    ticket = {
        "ticket_id": "W-" + uuid.uuid4().hex[:8].upper(),
        "received_at": datetime.now().isoformat(timespec="seconds"),
        "channel": "web",
        "phone": body.phone,
        "message": body.message,
    }
    conn = db.connect()
    try:
        result = process_ticket(conn, ticket, db.get_outages(conn))
        db.save_ticket(conn, result)
    except Exception:
        log.exception("Could not process ticket %s", ticket["ticket_id"])
        raise HTTPException(status_code=503, detail="Our system is busy. Please try again in a minute.")
    finally:
        conn.close()
    return result


@app.get("/api/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: str, phone: str):
    conn = db.connect()
    row = db.get_ticket(conn, ticket_id.strip().upper())
    conn.close()
    if row is None or row["phone"] != phone.strip():
        raise HTTPException(status_code=404, detail="No ticket found with that ID and number.")
    return dict(row)


# ---- Manager dashboard (no login yet: Lesson 9 adds one) ----
class ManagerTicket(BaseModel):
    ticket_id: str
    received_at: str
    phone: str
    customer: str | None
    message: str
    status: str
    category: str | None
    priority: str | None
    team: str | None
    sla_due: str | None
    summary: str | None
    draft: str | None
    reply: str | None


class Approval(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reply: str = Field(min_length=1, max_length=1000)


@app.get("/api/manager/stats")
def manager_stats():
    conn = db.connect()
    counts = db.ticket_counts(conn)
    conn.close()
    return counts


@app.get("/api/manager/pending", response_model=list[ManagerTicket])
def manager_pending():
    conn = db.connect()
    rows = db.pending_tickets(conn)
    conn.close()
    return [dict(row) for row in rows]


@app.get("/api/manager/tickets", response_model=list[ManagerTicket])
def manager_recent():
    conn = db.connect()
    rows = db.recent_tickets(conn)
    conn.close()
    return [dict(row) for row in rows]


def finish_decision(conn, ticket_id, changed):
    row = db.get_ticket(conn, ticket_id)
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="No ticket with that ID.")
    if not changed:
        raise HTTPException(status_code=409, detail="This ticket is not waiting for approval any more.")
    return dict(row)


@app.post("/api/manager/tickets/{ticket_id}/approve", response_model=ManagerTicket)
def approve(ticket_id: str, body: Approval):
    conn = db.connect()
    changed = db.approve_draft(conn, ticket_id, body.reply)
    return finish_decision(conn, ticket_id, changed)


@app.post("/api/manager/tickets/{ticket_id}/reject", response_model=ManagerTicket)
def reject(ticket_id: str):
    conn = db.connect()
    changed = db.reject_draft(conn, ticket_id)
    return finish_decision(conn, ticket_id, changed)


app.mount("/", StaticFiles(directory="web", html=True), name="web")
