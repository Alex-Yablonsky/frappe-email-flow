# Security Policy

Frappe Email Flow controls the timing of queued outgoing Frappe emails.
It does not replace SMTP, mail transport security, authentication, DNS records or the email provider.

## Security principles

- No external calls inside the `Email Queue.before_insert` hook.
- Fail-open behaviour by default.
- Critical emails should bypass delays by default.
- Provider credentials and API keys are not part of this app.
- Rule marker tokens must be unique per installation and should not be published.
- Logs are for diagnostics and should not contain secrets.

## Marker safety

For production matching, use visible ASCII-only markers such as:

```text
ID: <YOUR_UNIQUE_MARKER_TOKEN>
```

Use long, opaque, random marker values generated per installation.
Do not use predictable values, public examples or reusable sample tokens.

## Critical emails

Password resets, verification links, OTP / 2FA codes, account invitations, login alerts, billing messages and urgent security messages should bypass delays.

## Reporting security issues

Report security concerns privately to the project maintainer.
