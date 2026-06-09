from __future__ import annotations

import json
from typing import Any

import frappe
from frappe.utils import cint


def as_text(value: Any) -> str:
    """Return a safe lowercase-ish comparable text value without crashing on JSON/list values."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple, set)):
        return ", ".join(as_text(v) for v in value if v is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def normalize(value: Any) -> str:
    return as_text(value).strip().lower()


def contains(haystack: Any, needle: Any) -> bool:
    needle_norm = normalize(needle)
    if not needle_norm:
        return True
    return needle_norm in normalize(haystack)


def parse_text_or_json(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        return value


def joined_recipients(value: Any) -> str:
    parsed = parse_text_or_json(value)
    if isinstance(parsed, list):
        parts = []
        for item in parsed:
            if isinstance(item, dict):
                parts.append(item.get("email") or item.get("email_id") or as_text(item))
            else:
                parts.append(as_text(item))
        return ", ".join(p for p in parts if p)
    if isinstance(parsed, dict):
        return ", ".join(as_text(v) for v in parsed.values() if v)
    return as_text(value)


def get_attachment_info(doc: Any) -> dict[str, Any]:
    """Detect attachment presence defensively across Frappe versions/formats.

    Email Queue attachments may be empty, JSON text, a list, or another text format.
    If the field is non-empty but cannot be parsed, treat it as attachment present.
    """
    raw = getattr(doc, "attachments", None)
    if not raw:
        return {"has_attachment": False, "count": 0, "size_kb": 0}

    parsed = parse_text_or_json(raw)
    if isinstance(parsed, list):
        total_bytes = 0
        for item in parsed:
            if isinstance(item, dict):
                total_bytes += cint(item.get("size") or item.get("file_size") or item.get("size_bytes"))
        return {
            "has_attachment": len(parsed) > 0,
            "count": len(parsed),
            "size_kb": int(total_bytes / 1024) if total_bytes else 0,
        }

    if isinstance(parsed, dict):
        total_bytes = cint(parsed.get("size") or parsed.get("file_size") or parsed.get("size_bytes"))
        return {"has_attachment": True, "count": 1, "size_kb": int(total_bytes / 1024) if total_bytes else 0}

    # Non-empty unknown text format.
    return {"has_attachment": True, "count": 1, "size_kb": 0}


def safe_get_settings():
    try:
        return frappe.get_single("Email Flow Settings")
    except Exception:
        return frappe._dict(
            enabled=0,
            dry_run=0,
            log_matches=0,
            log_unmatched=0,
            fail_open=1,
            never_delay_critical_emails=1,
            max_delay_seconds=3600,
            do_not_override_existing_send_after=1,
            critical_subject_patterns="",
            critical_recipient_patterns="",
            debug_mode=0,
        )
