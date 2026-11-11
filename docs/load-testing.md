# HTTP workload methodology

The workload and thresholds are fictional. Visitor/Member population weights are 80/20, with 1–3s and 2–5s think time. Each user seeds an isolated identity/catalog. Data preparation is excluded from latency/error-rate denominators but its failures are fatal. Dynamic URLs are grouped by endpoint and response status/content/key presence is checked.

`python scripts/run_load.py smoke` owns server readiness, cleanup and a fresh SQLite file. Smoke has a deterministic initial journey, requires all nine endpoints and zero failures, and makes no latency-SLO claim. Longer profiles require errors <1%, per-endpoint p95 GET≤500ms and POST/DELETE≤300ms, at least 20 samples. Inconclusive exits 2, violation 1, pass 0. This low sample threshold is only a demonstration minimum.

Profiles are smoke (5/30s), load (ramp to 50, hold and down to 170s), stress (50→200 stages), spike (10→150 at 140/s), soak (50/30min) and breakpoint (+200 stages). Run separately; preserve report files before repeating a profile. No unexecuted profile is described as successful.

HTML/CSV, gate, source manifest, environment and attempted resources are saved. Same-host generation, serialized SQLite writes and simulated providers limit conclusions. CPU/RSS access may be denied; unavailable measurements must remain explicit. Locust does not measure browser rendering. Verification contains the executed results for this sanitized release, without older staging artifacts.
