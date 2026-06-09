import frappe

from frappe_email_flow.matcher import match_rule


def test_subject_and_attachment_match():
    doc = frappe._dict(
        subject="Your report is ready",
        recipients="user@example.com",
        cc="",
        sender="pagalba@example.com",
        reference_doctype="CRM Lead",
        reference_name="CRM-LEAD-TEST",
        message="",
        attachments='[{"size": 2048}]',
    )
    rule = frappe._dict(
        reference_doctype="CRM Lead",
        subject_contains="TOP 10",
        recipient_contains="@",
        has_attachment="Yes",
        min_attachment_size_kb=1,
        max_attachment_size_kb=10,
    )
    result = match_rule(doc, rule)
    assert result.matched


def test_subject_mismatch():
    doc = frappe._dict(subject="Confirmation", recipients="user@example.com", attachments="")
    rule = frappe._dict(subject_contains="TOP 10", has_attachment="Any")
    result = match_rule(doc, rule)
    assert not result.matched
