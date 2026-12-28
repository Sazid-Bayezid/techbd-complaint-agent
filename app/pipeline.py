import logging
from datetime import datetime

from app import db, rules
from app.triage import draft_reply, triage

log = logging.getLogger(__name__)


def process_ticket(conn, ticket, outages):
    result = {
        **ticket,
        "customer": None,
        "status": None,
        "category": None,
        "priority": None,
        "language": None,
        "location": None,
        "summary": None,
        "team": None,
        "sla_due": None,
        "outage_id": None,
        "reply": None,
        "draft": None,
        "processed_at": datetime.now().isoformat(timespec="seconds"),
    }

    # 1. Code: reject numbers that cannot exist (typos in web forms)
    if not rules.is_valid_phone(ticket["phone"]):
        result.update(status="rejected", reply="Please send us a valid TechBD number.")
        return result

    # 2. Code: look the customer up in our database
    customer = db.get_customer(conn, ticket["phone"])
    if customer is not None:
        result["customer"] = customer["name"]

    # 3. AI: understand the free-text message
    t = triage(ticket["message"])
    result.update(
        category=t.category.value,
        language=t.language.value,
        location=t.location,
        summary=t.summary,
    )

    # 4. Code: answer account questions straight from the database
    if t.category.value == "ACCOUNT_INFO":
        if customer is None:
            result.update(status="rejected", reply="This number is not registered with TechBD.")
        else:
            result.update(status="auto_resolved", team="Self-Service", reply=rules.account_reply(customer))
        return result

    # 5. Code: apply company policy - priority, team, deadline
    priority = rules.final_priority(t.priority.value, customer)
    team = rules.TEAM_BY_CATEGORY[t.category.value]
    due = rules.sla_due(ticket["received_at"], priority)
    result.update(status="open", priority=priority, team=team, sla_due=due)

    # 6. Code: if there is a known outage in that area, say so
    outage = rules.find_outage(t.location, outages) if t.category.value == "NETWORK" else None
    if outage is not None:
        result.update(outage_id=outage["outage_id"], reply=rules.outage_reply(outage))
        return result

    result["reply"] = rules.ack_reply(ticket["ticket_id"], team, due)

    # 7. AI drafts a personal answer; it waits until a manager approves it
    if rules.needs_approval(t.category.value, priority):
        result.update(
            status="pending_approval",
            draft=draft_reply(ticket["message"], result["customer"], t.language.value),
        )
    return result


def run(csv_path):
    conn = db.connect()
    db.init_db(conn)
    outages = db.get_outages(conn)
    counts = {"processed": 0, "skipped": 0, "failed": 0}

    for ticket in db.load_csv(csv_path):
        if db.ticket_exists(conn, ticket["ticket_id"]):
            counts["skipped"] += 1
            continue
        try:
            result = process_ticket(conn, ticket, outages)
        except Exception as e:
            counts["failed"] += 1
            log.error("%s failed, will retry on next run: %s", ticket["ticket_id"], e)
            continue

        db.save_ticket(conn, result)
        counts["processed"] += 1
        log.info(
            "%s %-13s %-12s %-6s %-18s | %s",
            result["ticket_id"], result["status"], result["category"], result["priority"],
            result["team"], result["reply"],
        )

    conn.close()
    return counts