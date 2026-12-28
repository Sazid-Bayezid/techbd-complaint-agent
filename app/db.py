import csv
import sqlite3
from datetime import datetime

from app.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    phone        TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    plan         TEXT NOT NULL,
    balance_taka INTEGER NOT NULL,
    data_mb      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS outages (
    outage_id    TEXT PRIMARY KEY,
    area         TEXT NOT NULL,
    started_at   TEXT NOT NULL,
    expected_fix TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id    TEXT PRIMARY KEY,
    received_at  TEXT NOT NULL,
    channel      TEXT NOT NULL,
    phone        TEXT NOT NULL,
    message      TEXT NOT NULL,
    customer     TEXT,
    status       TEXT NOT NULL,
    category     TEXT,
    priority     TEXT,
    language     TEXT,
    location     TEXT,
    summary      TEXT,
    team         TEXT,
    sla_due      TEXT,
    outage_id    TEXT,
    reply        TEXT,
    processed_at TEXT NOT NULL,
    draft        TEXT,
    reviewed_at  TEXT
);
"""

# Columns added after Lesson 1. Older databases get them through migrate().
NEW_TICKET_COLUMNS = {"draft": "TEXT", "reviewed_at": "TEXT"}


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def load_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def migrate(conn):
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(tickets)")}
    for column, kind in NEW_TICKET_COLUMNS.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE tickets ADD COLUMN {column} {kind}")


def init_db(conn):
    conn.executescript(SCHEMA)
    migrate(conn)
    conn.executemany(
        "INSERT OR IGNORE INTO customers VALUES (:phone, :name, :plan, :balance_taka, :data_mb)",
        load_csv("data/customers.csv"),
    )
    conn.executemany(
        "INSERT OR IGNORE INTO outages VALUES (:outage_id, :area, :started_at, :expected_fix)",
        load_csv("data/outages.csv"),
    )
    conn.commit()


def get_customer(conn, phone):
    return conn.execute("SELECT * FROM customers WHERE phone = ?", (phone,)).fetchone()


def get_outages(conn):
    return conn.execute("SELECT * FROM outages").fetchall()


def get_ticket(conn, ticket_id):
    return conn.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone()


def ticket_exists(conn, ticket_id):
    row = conn.execute("SELECT 1 FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone()
    return row is not None


def save_ticket(conn, ticket):
    conn.execute(
        """
        INSERT INTO tickets (
            ticket_id, received_at, channel, phone, message, customer,
            status, category, priority, language, location, summary,
            team, sla_due, outage_id, reply, processed_at, draft
        ) VALUES (
            :ticket_id, :received_at, :channel, :phone, :message, :customer,
            :status, :category, :priority, :language, :location, :summary,
            :team, :sla_due, :outage_id, :reply, :processed_at, :draft
        )
        """,
        ticket,
    )
    conn.commit()


def pending_tickets(conn):
    return conn.execute(
        "SELECT * FROM tickets WHERE status = 'pending_approval' ORDER BY sla_due"
    ).fetchall()


def recent_tickets(conn, limit=50):
    return conn.execute(
        "SELECT * FROM tickets ORDER BY received_at DESC LIMIT ?", (limit,)
    ).fetchall()


def ticket_counts(conn):
    by_status = conn.execute("SELECT status, COUNT(*) AS n FROM tickets GROUP BY status")
    by_category = conn.execute(
        "SELECT category, COUNT(*) AS n FROM tickets WHERE category IS NOT NULL GROUP BY category"
    )
    return {
        "by_status": {row["status"]: row["n"] for row in by_status},
        "by_category": {row["category"]: row["n"] for row in by_category},
    }


def approve_draft(conn, ticket_id, reply):
    cursor = conn.execute(
        """
        UPDATE tickets SET status = 'answered', reply = ?, reviewed_at = ?
        WHERE ticket_id = ? AND status = 'pending_approval'
        """,
        (reply, datetime.now().isoformat(timespec="seconds"), ticket_id),
    )
    conn.commit()
    return cursor.rowcount == 1


def reject_draft(conn, ticket_id):
    cursor = conn.execute(
        """
        UPDATE tickets SET status = 'open', reviewed_at = ?
        WHERE ticket_id = ? AND status = 'pending_approval'
        """,
        (datetime.now().isoformat(timespec="seconds"), ticket_id),
    )
    conn.commit()
    return cursor.rowcount == 1