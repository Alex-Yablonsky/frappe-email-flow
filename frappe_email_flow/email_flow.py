from __future__ import annotations

import random
from datetime import timedelta
from typing import Any

import frappe
from frappe.utils import cint, now_datetime

from frappe_email_flow.matcher import get_email_context, match_rule
from frappe_email_flow.safe_patterns import DEFAULT_CRITICAL_SUBJECT_PATTERNS
from frappe_email_flow.utils import as_text, contains, safe_get_settings


class EmailFlowError(Exception):
    pass


def apply_email_flow_rules(doc: Any, method: str | None = None) -> None:
    """Apply Email Flow rules before Frappe inserts an Email Queue record.

    Safety rules:
    - no external calls;
    - fail-open by default;
    - do not delay critical emails by default;
    - do not run expensive scans.
    """
    settings = safe_get_settings()

    if not cint(getattr(settings, "enabled", 0)):
        return

    try:
        _apply_email_flow_rules_inner(doc, settings)
    except Exception as exc:
        frappe.log_error(frappe.get_traceback(), "Frappe Email Flow hook error")
        if cint(getattr(settings, "fail_open", 1)):
            _safe_write_log(doc, settings, matched=False, action="Error Fail Open", error=as_text(exc))
            return
        raise


def _apply_email_flow_rules_inner(doc: Any, settings: Any) -> None:
    original_send_after = getattr(doc, "send_after", None)

    if should_bypass_critical_email(doc, settings):
        if cint(getattr(settings, "log_matches", 0)):
            _safe_write_log(
                doc,
                settings,
                matched=False,
                action="Critical Bypass",
                original_send_after=original_send_after,
                new_send_after=original_send_after,
            )
        return

    if cint(getattr(settings, "do_not_override_existing_send_after", 1)) and original_send_after:
        if cint(getattr(settings, "log_unmatched", 0)):
            _safe_write_log(
                doc,
                settings,
                matched=False,
                action="Already Delayed",
                original_send_after=original_send_after,
                new_send_after=original_send_after,
            )
        return

    rules = get_enabled_rules_ordered()
    any_match = False

    for rule in rules:
        result = match_rule(doc, rule)
        if not result.matched:
            continue

        any_match = True
        delay_seconds = compute_delay_seconds(rule, settings)
        new_send_after = original_send_after

        if delay_seconds > 0:
            new_send_after = now_datetime() + timedelta(seconds=delay_seconds)

        dry_run = cint(getattr(settings, "dry_run", 0))
        if not dry_run:
            if delay_seconds > 0:
                doc.send_after = new_send_after
            priority_override = getattr(rule, "priority_override", None)
            if priority_override not in (None, ""):
                doc.priority = cint(priority_override)

        if cint(getattr(settings, "log_matches", 1)):
            _safe_write_log(
                doc,
                settings,
                rule=rule,
                matched=True,
                action=getattr(rule, "action", ""),
                delay_seconds=delay_seconds,
                original_send_after=original_send_after,
                new_send_after=new_send_after,
                dry_run=dry_run,
            )

        increment_rule_match_count(rule)

        if cint(getattr(rule, "stop_after_match", 1)):
            break

    if not any_match and cint(getattr(settings, "log_unmatched", 0)):
        _safe_write_log(
            doc,
            settings,
            matched=False,
            action="No Matching Rule",
            original_send_after=original_send_after,
            new_send_after=original_send_after,
        )


def get_enabled_rules_ordered() -> list[Any]:
    return frappe.get_all(
        "Email Flow Rule",
        filters={"enabled": 1},
        fields=["*"],
        order_by="priority asc, creation asc",
    )


def compute_delay_seconds(rule: Any, settings: Any) -> int:
    action = as_text(getattr(rule, "action", "No Delay")) or "No Delay"
    global_max = cint(getattr(settings, "max_delay_seconds", 3600)) or 3600

    if action == "No Delay":
        return 0

    if action == "Fixed Delay":
        delay = cint(getattr(rule, "fixed_delay_seconds", 0))
        return _validate_delay(delay, global_max)

    if action == "Random Delay Range":
        min_delay = cint(getattr(rule, "min_delay_seconds", 0))
        max_delay = cint(getattr(rule, "max_delay_seconds", 0))
        if max_delay < min_delay:
            raise EmailFlowError("Random delay max cannot be lower than min")
        if max_delay == 0:
            return 0
        return _validate_delay(random.randint(min_delay, max_delay), global_max)

    raise EmailFlowError(f"Unsupported Email Flow action: {action}")


def _validate_delay(delay_seconds: int, global_max: int) -> int:
    delay_seconds = cint(delay_seconds)
    if delay_seconds < 0:
        raise EmailFlowError("Delay cannot be negative")
    if global_max and delay_seconds > global_max:
        raise EmailFlowError(f"Delay {delay_seconds}s exceeds global max {global_max}s")
    return delay_seconds


def should_bypass_critical_email(doc: Any, settings: Any) -> bool:
    if not cint(getattr(settings, "never_delay_critical_emails", 1)):
        return False

    ctx = get_email_context(doc)
    subject_patterns = _split_patterns(getattr(settings, "critical_subject_patterns", ""))
    recipient_patterns = _split_patterns(getattr(settings, "critical_recipient_patterns", ""))

    if not subject_patterns:
        subject_patterns = DEFAULT_CRITICAL_SUBJECT_PATTERNS

    subject_and_message = f"{ctx.get('subject', '')}\n{ctx.get('message', '')}"
    for pattern in subject_patterns:
        if contains(subject_and_message, pattern):
            return True

    for pattern in recipient_patterns:
        if contains(ctx.get("recipients", ""), pattern):
            return True

    return False


def _split_patterns(value: Any) -> list[str]:
    text = as_text(value)
    return [line.strip() for line in text.splitlines() if line.strip()]


def increment_rule_match_count(rule: Any) -> None:
    try:
        frappe.db.set_value(
            "Email Flow Rule",
            rule.name,
            {
                "last_matched_on": now_datetime(),
                "match_count": cint(getattr(rule, "match_count", 0)) + 1,
            },
            update_modified=False,
        )
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Frappe Email Flow rule match counter error")


def _safe_write_log(doc: Any, settings: Any, **kwargs: Any) -> None:
    try:
        write_log(doc, **kwargs)
    except Exception:
        if cint(getattr(settings, "debug_mode", 0)):
            frappe.log_error(frappe.get_traceback(), "Frappe Email Flow log write error")


def write_log(
    doc: Any,
    rule: Any | None = None,
    matched: bool = False,
    action: str = "",
    delay_seconds: int = 0,
    original_send_after: Any | None = None,
    new_send_after: Any | None = None,
    dry_run: bool = False,
    error: str | None = None,
) -> None:
    ctx = get_email_context(doc)
    email_queue_name = getattr(doc, "name", None)

    log_doc = frappe.new_doc("Email Flow Log")
    if email_queue_name and not as_text(email_queue_name).startswith("new-"):
        log_doc.email_queue = email_queue_name
    log_doc.communication = getattr(doc, "communication", None)
    log_doc.reference_doctype = ctx.get("reference_doctype")
    log_doc.reference_name = ctx.get("reference_name")
    if rule:
        log_doc.rule = getattr(rule, "name", None)
        log_doc.rule_name_snapshot = getattr(rule, "rule_name", None) or getattr(rule, "name", None)
    log_doc.matched = cint(matched)
    log_doc.action = action
    log_doc.delay_seconds = cint(delay_seconds)
    log_doc.original_send_after = original_send_after
    log_doc.new_send_after = new_send_after
    log_doc.subject_snapshot = ctx.get("subject")
    log_doc.recipients_snapshot = ctx.get("recipients")
    log_doc.cc_snapshot = ctx.get("cc")
    log_doc.sender_snapshot = ctx.get("sender")
    log_doc.dry_run = cint(dry_run)
    log_doc.error = error
    log_doc.insert(ignore_permissions=True)
