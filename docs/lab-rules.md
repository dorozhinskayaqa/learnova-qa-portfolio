# Fictional lab rules — 3.0

This is a standalone synthetic acceptance contract. Semantic state names are lab identifiers, not IDs from an external specification. No original work documents, private references or original screenshots are part of this repository.

## Workshop booking

Workshop cards open details. A workshop can be retired, full, ticket-only, Pass-only or offered through both routes. Existing reservations remain visible; additional tickets can be bought when paid booking is enabled. Retired/full states take precedence over booking eligibility. A Pass must be active or in its `renewal_window`, have a positive/unlimited balance, and cover the workshop's **topic**, not its geography.

The Core ticket is included in the Pass. Plus is a separate paid ticket; it is visible but disabled in Pass flows. Two or more active ticket types open a chooser, one/zero skips it. The backend independently validates the option and purchase route. No implicit Plus upgrade exists.

Reservation consumes one limited unit, creates one ticket and grant, queues one synthetic CRM/email intent, removes a saved item and shows confirmation. Closing the confirmation, including the lab's 12-second timeout, opens attendee details. Repeated reservation returns 409 without another effect. External delivery and attendee-profile persistence are not implemented.

Ticket quantity is a JSON integer 1–10. Omission defaults to 1; null, booleans, numeric strings and floats are rejected. Orders and issued quantities agree. Retired/full booking is 409, a forbidden paid route is 403, unknown product/option/tariff is 422. Rejection changes no business state.

## Digital resources

A series contains ordered sessions. Resource states include upcoming/live/recorded, recording availability, owned access and the offered purchase route. The catalog state is input data; scheduling aggregation is not implemented. An owned series can resume its first session at a saved position. A session opened inside a series retains the selected session and sidebar; granting an included free session **does not unlock siblings**.

A synthetic free preview lasts **48 hours**, UTC interval `[issued_at, issued_at+48h)`. Expiry removes access and retains history; there is no second preview for the same resource. An active Pass supersedes the ended-preview invitation. Server and browser clocks are controlled independently in tests.

Limited Pass access charges only missing sessions, one unit each. Repeating or concurrently requesting the same grant returns owned access without another debit or grant. Unlimited grants do not decrement. A query parameter alone cannot mark a locked resource playing. The player is a textual state model, not a real video engine.

## Price and presentation decisions

All amounts are invented. EUR/USD uses a fixed demonstration rate of 1.10. Prices round half up to integers. Promotion and personal discount do not stack; the larger wins. Checkout uses the current price, not a reserved quote. The open page refreshes at a known promotion end.

Rewards are **3%** of current EUR price, rounded half up. One demo point is valued at €1. A positive balance offers spending instead. Installments use base price/months and half-up rounding; provider flags determine availability. Workshop hours and language are synthetic content attributes. Attribute filtering excludes only false/null, preserving numeric 0.

Saved items are unique/idempotent. A mobile pinned bar follows the currently active primary action and preserves ticket/quantity context. It hides while that original control is visible and on desktop. Purchase urgency appears only for purchase-related controls, never beside Watch on already-owned content. App business mode replaces Pass checkout with a contact form; it is not a PWA/offline implementation.

Modal focus moves inside, wraps with Tab/Shift+Tab, returns to an available trigger on Escape, and makes the background inert. Arrow keys/Home/End activate tabs and corresponding panels. Sticky UI must not cover focusable controls. These are selected accessibility interactions, not a conformance certification.

## API and storage invariants

The synthetic sid cookie selects an isolated lab identity. Protected pages and APIs reject a missing/unknown identity with 401. In explicitly enabled demo mode, the root page redirects a missing, unknown or expired identity to the demo bootstrap; a valid identity opens the catalog without resetting state. The bootstrap creates a fresh synthetic identity. Debug seeding/state/clock and the demo bootstrap require explicit opt-in and are disabled by default. This identity mechanism is not production login.

An optional checkout Idempotency-Key is scoped to identity and identical JSON. Replay returns the original order with 200; a changed body conflicts with 409. A new valid request without the key is a separate purchase. The browser preserves the key after a lost response and creates a new key for a new checkout intent.

SQLite commits session configuration, tickets, grants, orders and local outbox in one transaction. SQL failure rolls back all effects. Unchanged reads do not rewrite state. Seven-day retention and a 2000-session maximum remove associated rows through foreign-key cascades. SQL is a small JSON-configuration/relational-ledger design, not a production learning platform.

## Observability

Functional load smoke requires all nine endpoints and zero failures, without a latency claim. Longer profiles use chosen demo thresholds: errors <1%, p95 GET≤500ms and POST/DELETE≤300ms, at least 20 samples per endpoint. Insufficient data is exit 2, violation exit 1, pass exit 0. Twenty samples is only a low demonstration minimum. CPU/RSS unavailability and same-host generation limit conclusions.

The state presets and independent UI tables implement these rules. Traceability records partial coverage where combinations/properties are sampled. Implementation and execution status remain separate.
