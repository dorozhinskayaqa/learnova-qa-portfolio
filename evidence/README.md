# Retained evidence

- `ci/run.json`: actual GitHub run, tested commit, job summaries and original downloadable-artifact SHA-256 digests. The six XML files are unmodified contents of those four CI ZIPs: fast, Chromium, compatibility and three stability repeats. All assert zero failure/error/skip.
- `local/mutation-smoke.json`: three targeted mutants and their real failing-test summaries.
- `local/smoke/` and `local/load/`: measured endpoint CSVs, gate assessment, environment, attempted resource samples and application/load source hashes. Setup requests are kept separately and excluded from the reported request totals.
- `ui/checkout.png`: selected manual in-app-browser check of three Plus tickets at €800 each. This screenshot is illustrative evidence, not a substitute for the automated browser suite.
- `verification.json`: compact results. `sha256.json` hashes the retained files except itself.

The CI reference is the executed baseline commit. The retained results and inventories belong to the 11 November baseline; current collection is in docs/test-inventory.json. Local load manifests identify the exact app/load files that were measured, rather than a promise that future revisions are identical. The 13 November root-entry fix changes application files and adds regressions; it is verified separately in the current workflow. No new latency or capacity claim is inferred from the older load experiment. CI artifacts on GitHub expire after 14 days, so the baseline XML evidence is retained here.

Only results from the synthetic release are included. Work documents, earlier staging reports, personal machine paths and full job logs are excluded. No benchmark from a different source revision is relabelled as this release.
