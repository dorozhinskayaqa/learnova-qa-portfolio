# Retained evidence

- `ci/run.json`: actual GitHub run, tested commit, job summaries and original downloadable-artifact SHA-256 digests. The six XML files are unmodified contents of those four CI ZIPs: fast, Chromium, compatibility and three stability repeats. All assert zero failure/error/skip.
- `local/mutation-smoke.json`: three targeted mutants and their real failing-test summaries.
- `local/smoke/` and `local/load/`: measured endpoint CSVs, gate assessment, environment, attempted resource samples and application/load source hashes. Setup requests are kept separately and excluded from the reported request totals.
- `ui/checkout.png`: selected manual in-app-browser check of three Plus tickets at €800 each. This screenshot is illustrative evidence, not a substitute for the automated browser suite.
- `verification.json`: compact results. `sha256.json` hashes the retained files except itself.

The CI reference is the executed code commit. Later commits add evidence/documentation and clarify diagnostic test names without changing assertions or application behaviour; a shell comment was corrected to describe exit code 2. The local load manifests match the delivered files, including that comment. CI artifacts on GitHub expire after 14 days, so XML evidence is retained here. The inventory in verification.json belongs to that recorded run; the current collection hash is in docs/test-inventory.json.

Only results from the synthetic release are included. Work documents, earlier staging reports, personal machine paths and full job logs are excluded. No benchmark from a different source revision is relabelled as this release.
