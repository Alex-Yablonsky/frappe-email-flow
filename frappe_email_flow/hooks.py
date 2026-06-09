app_name = "frappe_email_flow"
app_title = "Frappe Email Flow"
app_publisher = "Yablonsky.io"
app_description = "Provider-neutral email queue rules, delays and flow control for Frappe"
app_email = "support@yablonsky.io"
app_license = "MIT"
app_logo_url = "/assets/frappe_email_flow/email_flow_logo.svg"

# Document Events
# Keep the hook fast and deterministic. No external calls here.
doc_events = {
    "Email Queue": {
        "before_insert": "frappe_email_flow.email_flow.apply_email_flow_rules",
    }
}

# Fixtures
fixtures = [
    {
        "dt": "Workspace",
        "filters": [["module", "=", "Frappe Email Flow"]],
    },
    {
        "dt": "Desktop Icon",
        "filters": [["app", "=", "frappe_email_flow"]],
    }
]
