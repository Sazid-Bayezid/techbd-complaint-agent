import pytest

from app import rules

PREPAID = {"name": "Rahim", "plan": "Prepaid Basic", "balance_taka": 250, "data_mb": 1200}
POSTPAID = {"name": "Tanvir", "plan": "Postpaid 999", "balance_taka": 0, "data_mb": 20480}
OUTAGES = [{"outage_id": "OUT-1", "area": "Uttara", "expected_fix": "18:00"}]


@pytest.mark.parametrize("phone", ["01711000001", "01311234567", "01999999999"])
def test_valid_phones(phone):
    assert rules.is_valid_phone(phone)


@pytest.mark.parametrize("phone", ["0171100", "01211000001", "8801711000001", "0171100000a", ""])
def test_invalid_phones(phone):
    assert not rules.is_valid_phone(phone)


def test_postpaid_customers_get_priority_raised():
    assert rules.final_priority("LOW", POSTPAID) == "MEDIUM"
    assert rules.final_priority("HIGH", POSTPAID) == "HIGH"


def test_prepaid_and_unknown_customers_keep_ai_priority():
    assert rules.final_priority("LOW", PREPAID) == "LOW"
    assert rules.final_priority("LOW", None) == "LOW"


def test_sla_deadline():
    assert rules.sla_due("2026-12-10T09:00:00", "HIGH") == "2026-12-10T13:00"
    assert rules.sla_due("2026-12-10T09:00:00", "LOW") == "2026-12-13T09:00"


def test_outage_found_by_area_inside_longer_location():
    assert rules.find_outage("Uttara Sector 7", OUTAGES)["outage_id"] == "OUT-1"


def test_no_outage_for_other_or_missing_location():
    assert rules.find_outage("Dhanmondi", OUTAGES) is None
    assert rules.find_outage(None, OUTAGES) is None


def test_billing_and_urgent_tickets_need_approval():
    assert rules.needs_approval("BILLING", "LOW")
    assert rules.needs_approval("NETWORK", "HIGH")
    assert not rules.needs_approval("SIM", "MEDIUM")


def test_account_reply_uses_database_numbers():
    assert "250 taka" in rules.account_reply(PREPAID)
    assert "1200 MB" in rules.account_reply(PREPAID)