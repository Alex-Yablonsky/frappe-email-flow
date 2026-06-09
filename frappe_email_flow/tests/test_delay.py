import frappe

from frappe_email_flow.email_flow import compute_delay_seconds, should_bypass_critical_email


def test_fixed_delay():
    rule = frappe._dict(action="Fixed Delay", fixed_delay_seconds=120)
    settings = frappe._dict(max_delay_seconds=3600)
    assert compute_delay_seconds(rule, settings) == 120


def test_random_delay_range():
    rule = frappe._dict(action="Random Delay Range", min_delay_seconds=15, max_delay_seconds=30)
    settings = frappe._dict(max_delay_seconds=3600)
    delay = compute_delay_seconds(rule, settings)
    assert 15 <= delay <= 30


def test_critical_password_reset_bypass():
    doc = frappe._dict(subject="Reset password", message="", recipients="user@example.com", attachments="")
    settings = frappe._dict(never_delay_critical_emails=1, critical_subject_patterns="", critical_recipient_patterns="")
    assert should_bypass_critical_email(doc, settings)
