import frappe
from frappe.model.document import Document
from frappe.utils import cint

from frappe_email_flow.safe_patterns import DEFAULT_CRITICAL_SUBJECT_PATTERNS


class EmailFlowSettings(Document):
    def validate(self):
        if cint(self.max_delay_seconds) < 0:
            frappe.throw("Max Delay Seconds cannot be negative")
        if cint(self.default_random_max_seconds) and cint(self.default_random_max_seconds) < cint(self.default_random_min_seconds):
            frappe.throw("Default Random Max Seconds cannot be lower than Default Random Min Seconds")

    def before_save(self):
        if not self.critical_subject_patterns:
            self.critical_subject_patterns = "\n".join(DEFAULT_CRITICAL_SUBJECT_PATTERNS)
