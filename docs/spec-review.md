# Lab decision review

The acceptance contract is [lab-rules.md](lab-rules.md). This note resolves presentation choices used by the state resolvers and the independent UI tables.

- Ownership takes precedence over purchase prompts. Already-owned content offers Watch without a purchase countdown.
- A pinned bar follows the active control. If a primary purchase control is absent, the eligible secondary control becomes its source; an app contact action is not treated as a payment.
- A selected session inside a series keeps its context. An included free session grants only itself, leaving siblings locked.
- A Pass covers topics. Location is descriptive workshop content and does not establish eligibility.
- `renewal_window` is an explicitly eligible synthetic Pass state. The 48-hour resource preview is a separate entitlement with an exact UTC expiry boundary.

These are deliberate fictional rules. The [traceability map](traceability.md) records selected automated examples; the [scope](strategy.md) records what this small model cannot demonstrate.
