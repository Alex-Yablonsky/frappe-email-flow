# Changelog

## v1.0.3

- Added migration-safe standard Desk Workspace file.
- Fixed Email Flow Workspace being removed during bench migrate as an orphan Workspace.
- Preserved existing Email Flow Settings, Rules and Logs.

## v1.0.2

- Added Desk workspace fixture.
- Added Desktop app icon fixture.
- Added Email Flow app icon.
- Improved public README documentation.
- Added marker-based matching documentation.
- Added critical email safety documentation.
- Added dry-run rollout guidance.
- Removed site-specific setup documentation from the public repository.
- Removed site-specific strings from tests.

## v1.0.1

- Fixed package metadata to avoid forcing dependency resolver changes in existing Frappe benches.
- Recommended installing the app with `pip install -e apps/frappe_email_flow --no-deps` for local bench development.

## v1.0.0

Initial public core release candidate / development starter:

- App skeleton.
- Settings, Rule and Log DocType definitions.
- `Email Queue.before_insert` hook.
- Rule matcher.
- Delay engine.
- Critical email bypass.
- Backend simulator.
- Starter tests.
