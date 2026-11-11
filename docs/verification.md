# Verification status

This file will be updated with the sanitized release's actual local and GitHub results. Earlier staging reports and screenshots are deliberately excluded. Until a run is recorded, implemented browser/compatibility/stability checks are not claimed green.

Local package resolution is pinned in requirements.lock. The inventory currently contains 493 parametrized instances, including 219 fast unit/API/integration checks and 274 UI-layer checks (two of those do not launch a browser). The macOS sandbox denies direct Chromium process launch; GitHub Actions provides the browser runner.
