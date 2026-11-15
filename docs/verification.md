# Verification

## Industrial visual redesign — 15 November 2026

The interface now uses an original industrial visual system inspired by Terminal Industries. The current inventory contains 501 instances: 111 unit, 96 API, 17 integration and 277 UI-layer checks. All 224 local fast checks passed. Two responsive browser journeys cover a 375px mobile viewport and a 1280px desktop viewport through catalog, ticket choice, checkout and the app-mode Pass contact form, including horizontal overflow and focused-action occlusion. They also join the Firefox/WebKit compatibility subset.

The Page Object scroll helper now uses document coordinates and the measured header height. The pinned control accounts for the floating header. Existing business assertions, roles and action names remain in place. Full browser and repeat results are recorded in [GitHub Actions](https://github.com/dorozhinskayaqa/learnova-qa-portfolio/actions/workflows/tests.yml); prepared checks alone are not claimed successful. Retained baseline evidence below belongs to its recorded source revision.

## Demo entry fix — 13 November 2026

The root URL in explicit demo mode now bootstraps a missing, unknown or expired identity. A valid identity keeps its state. Ordinary application mode still rejects anonymous access and does not expose the demo bootstrap.

Five integration regressions cover those partitions and state preservation. A browser smoke checks a fresh root visit followed by the home link. The inventory at this fix was 499 instances: 111 unit, 96 API, 17 integration and 275 UI-layer checks, including two non-browser table guards. The local fast suite passed all 224 cases. Current browser and load-smoke execution is recorded in [GitHub Actions](https://github.com/dorozhinskayaqa/learnova-qa-portfolio/actions/workflows/tests.yml).

## Retained baseline — 11 November 2026

[Successful baseline run](https://github.com/dorozhinskayaqa/learnova-qa-portfolio/actions/runs/43000402926) tested commit `dd3c510adaedbf52e95b5d7b17e04aeade039ec4`. All five jobs passed. [Retained evidence](../evidence/README.md) contains the original CI XMLs and measured load data for that revision. These are historical baseline results; they do not claim that later application files match the old source manifests or that a new latency experiment has been performed.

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

Local environment: Python 3.12.10, exact packages in requirements.lock and per-profile environment files. Source manifests identify the app/load files measured for this baseline; later versions may differ. macOS denied a direct Playwright Chromium launch; GitHub supplies the successful automated browser results. The separate manual browser check verified Plus/quantity/total navigation and the rewritten synthetic copy.

Original source requirements and pre-anonymization evidence were never uploaded. [Privacy boundary](privacy.md) describes the checks and their limits. Payments/media/provider delivery remain simulations; SQL persistence and HTTP transactions are real.
