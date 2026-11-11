# Risk, oracle and scope

The lab is organized around invariants: avoid duplicate debit, keep order/ticket data consistent, expire temporary access, validate inputs, isolate identities and preserve a recoverable UI after failure.

Unit tests cover arithmetic, semantic resolver states, value/type partitions and gate policy. API tests use real HTTP, JSON Schema, complete rejected-state comparisons, barriers for concurrent requests and independent identities. SQLite tests query rows directly, reopen a file, check constraints and inject a trigger failure. Browser tests cover rendering, wiring, contextual checkout, focus, tabs and selected network failures.

Each test seeds a fresh synthetic identity. Independent xdist workers are different from deliberate same-identity concurrency. Expected values live in tests, not imported view constants. A SQL oracle is separate from the debug JSON endpoint. Neither separation guarantees a correct business interpretation; lab decisions are explicit in lab-rules.md.

Time checks advance server UTC for the 48h boundary; browser time separately controls countdown/rendering. The CI repeats risky UI scenarios independently and stops on failure rather than retrying away evidence. Three targeted mutants reintroduce representative faults in temporary copies; they are not a whole-project score.

SQLite uses BEGIN IMMEDIATE and a per-instance RLock. Separate app instances share database serialization. Unchanged reads skip persistence; a trigger regression protects this. Some eligible resource-open flows retain idempotent GET side effects for the small demo; production REST would normally use an explicit POST.

Not modelled: seat-level competition between distinct users, separate real library accounting, provider delivery, actual video, installed app/offline behaviour, complete security/WCAG certification, real tax/FX and multi-node capacity. Workload/thresholds are synthetic choices. Counts are an inventory, not a coverage percentage.
