# Verification — 11 November 2026

[Actual successful GitHub run](https://github.com/dorozhinskayaqa/learnova-qa-portfolio/actions/runs/43000402926) tested commit `dd3c510adaedbf52e95b5d7b17e04aeade039ec4`. All five jobs passed. [Retained evidence](../evidence/README.md) includes the original CI XMLs and machine-readable results. Later commits add evidence/documentation, preserve raw CSV line endings and clarify diagnostic test names. Assertions and application behaviour are unchanged.

| Check | Executed result | Scope |
| --- | --- | --- |
| Inventory | 493 collected instances | 111 unit, 96 API, 12 integration, 274 UI-layer |
| Local fast suite | 219 passed; four workers | Unit/API/SQLite/contracts; no skip/xfail |
| GitHub fast suite | 219 passed | Ubuntu, Python 3.12 |
| Chromium | 274 passed | Desktop and Pixel 7 emulation; includes two non-browser table guards |
| Firefox/WebKit | 4 passed | Two selected checks in each engine; focused compatibility only |
| Independent stability runs | 86 passed × 3 | Pinned/resilience subset; separate processes, no failure retries |
| GitHub load smoke | Exit 0 | All nine required endpoints; no latency claim |
| Selected mutation experiments | 3/3 detected | Zero filtering, duplicate debit, preview expiry; no global score |
| Local HTTP smoke | 102 measured requests, 0 failures | Five users, 30-second stage; all nine endpoints |
| Local HTTP load | 3473 measured requests, 0 failures | Ramp to 50 users, hold/down, 170-second profile; demo thresholds passed |

The minimum local load endpoint count was 37. Per-endpoint p95 values and raw CSVs are retained; the chosen minimum of 20 samples is a demonstration gate, not a statistically strong capacity estimate. Generation and server shared one macOS arm64 computer. CPU/RSS reads were denied and remain explicitly unavailable. Stress, spike, soak and breakpoint profiles are implemented but were not executed for this release.

Local environment: Python 3.12.10, exact packages in requirements.lock and per-profile environment files. Source manifests match the delivered app/load files. macOS denied a direct Playwright Chromium launch; GitHub supplies the successful automated browser results. The separate manual browser check verified Plus/quantity/total navigation and the rewritten synthetic copy.

Original source requirements and pre-anonymization evidence were never uploaded. [Privacy boundary](privacy.md) describes the checks and their limits. Payments/media/provider delivery remain simulations; SQL persistence and HTTP transactions are real.
