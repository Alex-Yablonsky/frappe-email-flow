from __future__ import annotations

from datetime import timedelta
from typing import Any

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

from frappe_email_flow.email_flow import compute_delay_seconds, get_enabled_rules_ordered, should_bypass_critical_email
from frappe_email_flow.matcher import get_email_context, match_rule
from frappe_email_flow.utils import safe_get_settings


@frappe.whitelist()
def simulate_email_flow(
    subject: str = "",
    recipients: str = "",
    cc: str = "",
    sender: str = "",
    message: str = "",
    reference_doctype: str = "",
    reference_name: str = "",
    email_account: str = "",
    has_attachment: str = "Any",
    attachment_size_kb: int = 0,
) -> dict[str, Any]:
    """Predict which Email Flow Rule would match without creating Email Queue."""
    settings = safe_get_settings()
    if not cint(getattr(settings, "enabled", 0)):
        return {"enabled": False, "matched": False, "reason": "Email Flow Settings is disabled"}

    fake_doc = frappe._dict(
        subject=subject,
        recipients=recipients,
        cc=cc,
        sender=sender,
        message=message,
        reference_doctype=reference_doctype,
        reference_name=reference_name,
        email_account=email_account,
        attachments=_fake_attachments(has_attachment, attachment_size_kb),
        send_after=None,
    )

    if should_bypass_critical_email(fake_doc, settings):
        return {
            "enabled": True,
            "matched": False,
            "reason": "Critical email bypass",
            "context": get_email_context(fake_doc),
        }

    for rule in get_enabled_rules_ordered():
        result = match_rule(fake_doc, rule)
        if not result.matched:
            continue

        delay_seconds = compute_delay_seconds(rule, settings)
        send_after_preview = None
        if delay_seconds > 0:
            send_after_preview = now_datetime() + timedelta(seconds=delay_seconds)

        return {
            "enabled": True,
            "matched": True,
            "matched_rule": rule.name,
            "rule_name": getattr(rule, "rule_name", None),
            "reason": result.reason,
            "action": getattr(rule, "action", None),
            "delay_seconds": delay_seconds,
            "send_after_preview": send_after_preview,
            "context": get_email_context(fake_doc),
        }

    return {
        "enabled": True,
        "matched": False,
        "reason": "No matching rule",
        "context": get_email_context(fake_doc),
    }


def _fake_attachments(has_attachment: str, attachment_size_kb: int) -> list[dict[str, int]] | str:
    if has_attachment == "Yes":
        return [{"size": cint(attachment_size_kb) * 1024}]
    if has_attachment == "No":
        return ""
    return ""
