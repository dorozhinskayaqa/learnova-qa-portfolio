# QA Lab release

This standalone synthetic release includes declarative lab rules, semantic state scenarios, UI/API/SQL checks, response contracts, retry/concurrency protection, 48h preview expiry and reproducible CI/load tooling. All external integrations are simulated; test evidence labels actual execution separately from implementation.

## 13 November 2026

The explicit demo launcher now accepts the root URL for new or expired sessions, preserves existing identities, and keeps ordinary application access protected. Startup instructions separate the interactive demo from test commands. Five integration cases and one browser journey guard the fix.
