from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from frappe.utils import cint

from frappe_email_flow.utils import as_text, contains, get_attachment_info, joined_recipients, normalize


@dataclass
class MatchResult:
    matched: bool
    reason: str = ""


def get_email_context(doc: Any) -> dict[str, Any]:
    attachments = get_attachment_info(doc)
    recipients = joined_recipients(getattr(doc, "recipients", ""))
    cc = joined_recipients(getattr(doc, "cc", ""))

    return {
        "subject": as_text(getattr(doc, "subject", "")),
        "message": as_text(getattr(doc, "message", "")),
        "sender": as_text(getattr(doc, "sender", "")),
        "recipients": recipients,
        "cc": cc,
        "reference_doctype": as_text(getattr(doc, "reference_doctype", "")),
        "reference_name": as_text(getattr(doc, "reference_name", "")),
        "email_account": as_text(getattr(doc, "email_account", "")),
        "has_attachment": bool(attachments.get("has_attachment")),
        "attachment_size_kb": cint(attachments.get("size_kb")),
    }


def _regex_matches(pattern: str, text: str) -> tuple[bool, str]:
    if not pattern:
        return True, ""
    if len(pattern) > 500:
        return False, "subject_regex is longer than 500 characters"
    try:
        return bool(re.search(pattern, text or "", flags=re.IGNORECASE)), ""
    except re.error as exc:
        return False, f"invalid subject_regex: {exc}"


def match_rule(doc: Any, rule: Any) -> MatchResult:
    ctx = get_email_context(doc)

    checks = [
        ("reference_doctype", getattr(rule, "reference_doctype", None), ctx["reference_doctype"]),
        ("reference_name_contains", getattr(rule, "reference_name_contains", None), ctx["reference_name"]),
        ("sender_contains", getattr(rule, "sender_contains", None), ctx["sender"]),
        ("recipient_contains", getattr(rule, "recipient_contains", None), ctx["recipients"]),
        ("cc_contains", getattr(rule, "cc_contains", None), ctx["cc"]),
        ("subject_contains", getattr(rule, "subject_contains", None), ctx["subject"]),
        ("message_contains", getattr(rule, "message_contains", None), ctx["message"]),
    ]

    email_account = getattr(rule, "email_account", None)
    if email_account and normalize(email_account) != normalize(ctx["email_account"]):
        return MatchResult(False, "email_account did not match")

    for label, expected, actual in checks:
        if expected and not contains(actual, expected):
            return MatchResult(False, f"{label} did not match")

    subject_regex = getattr(rule, "subject_regex", None)
    if subject_regex:
        ok, error = _regex_matches(subject_regex, ctx["subject"])
        if not ok:
            return MatchResult(False, error or "subject_regex did not match")

    has_attachment_rule = as_text(getattr(rule, "has_attachment", "Any")) or "Any"
    if has_attachment_rule == "Yes" and not ctx["has_attachment"]:
        return MatchResult(False, "has_attachment expected Yes")
    if has_attachment_rule == "No" and ctx["has_attachment"]:
        return MatchResult(False, "has_attachment expected No")

    min_size = cint(getattr(rule, "min_attachment_size_kb", 0))
    max_size = cint(getattr(rule, "max_attachment_size_kb", 0))
    size = cint(ctx["attachment_size_kb"])
    if min_size and size < min_size:
        return MatchResult(False, "attachment size below minimum")
    if max_size and size > max_size:
        return MatchResult(False, "attachment size above maximum")

    return MatchResult(True, "matched")
