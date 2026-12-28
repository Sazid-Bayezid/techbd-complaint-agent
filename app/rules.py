import re
from datetime import datetime, timedelta

PHONE_PATTERN = re.compile(r"^01[3-9]\d{8}$")

TEAM_BY_CATEGORY = {
    "NETWORK": "Network Operations",
    "BILLING": "Billing",
    "SIM": "SIM & Retail",
    "ACCOUNT_INFO": "Self-Service",
    "OTHER": "Customer Care",
}

SLA_HOURS = {"HIGH": 4, "MEDIUM": 24, "LOW": 72}

PRIORITY_UP = {"LOW": "MEDIUM", "MEDIUM": "HIGH", "HIGH": "HIGH"}


def is_valid_phone(phone):
    return bool(PHONE_PATTERN.match(phone))


def is_postpaid(customer):
    return customer is not None and customer["plan"].startswith("Postpaid")


def final_priority(ai_priority, customer):
    if is_postpaid(customer):
        return PRIORITY_UP[ai_priority]
    return ai_priority


def sla_due(received_at, priority):
    received = datetime.fromisoformat(received_at)
    return (received + timedelta(hours=SLA_HOURS[priority])).isoformat(timespec="minutes")


def find_outage(location, outages):
    if not location:
        return None
    for outage in outages:
        if outage["area"].lower() in location.lower():
            return outage
    return None


def needs_approval(category, priority):
    # Money complaints and urgent ones get a personal answer, checked by a person first.
    return category == "BILLING" or priority == "HIGH"


def account_reply(customer):
    return (
        f"Hi {customer['name']}, your balance is {customer['balance_taka']} taka "
        f"and you have {customer['data_mb']} MB of data left on {customer['plan']}."
    )


def outage_reply(outage):
    return (
        f"We know about a network problem in {outage['area']} and engineers are working on it. "
        f"Expected fix: {outage['expected_fix']}."
    )


def ack_reply(ticket_id, team, due):
    return f"We received your ticket {ticket_id}. Our {team} team will respond by {due}."