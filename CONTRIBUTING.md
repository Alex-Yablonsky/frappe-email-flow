# Contributing

This project follows a safety-first principle because it touches outbound email flow.

Rules for contributions:

1. Do not add blocking network calls inside `Email Queue.before_insert`.
2. Do not add AI calls inside `Email Queue.before_insert`.
3. Keep the hook fail-open by default.
4. Do not delay password reset, OTP, verification, invite or security emails by default.
5. Add tests for any change in matching or delay behavior.
