import frappe
from frappe.model.document import Document
from frappe.utils import cint


class EmailFlowRule(Document):
    def validate(self):
        if cint(self.priority) < 0:
            frappe.throw("Priority cannot be negative")

        action = self.action or "No Delay"
        if action == "Fixed Delay" and cint(self.fixed_delay_seconds) < 0:
            frappe.throw("Fixed Delay Seconds cannot be negative")

        if action == "Random Delay Range":
            if cint(self.min_delay_seconds) < 0:
                frappe.throw("Min Delay Seconds cannot be negative")
            if cint(self.max_delay_seconds) < cint(self.min_delay_seconds):
                frappe.throw("Max Delay Seconds cannot be lower than Min Delay Seconds")

        if self.subject_regex and len(self.subject_regex) > 500:
            frappe.throw("Subject Regex cannot be longer than 500 characters")
