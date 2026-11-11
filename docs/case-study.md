# A booking failure worth investigating

The lab's main risk is a user losing credits or receiving duplicate tickets when a request is repeated, delayed or interrupted. A successful status code alone cannot prove that the resulting state is correct.

The reservation oracle checks a full transition: balance −1, one ticket, one grant and one local CRM/email intent. A second reservation must return 409 with no additional effects. Two deliberately synchronized requests use the same identity; unrelated tests use separate identities. That distinction makes the concurrency experiment meaningful.

The checkout retry scenario covers a different failure. The server commits an order, but the browser loses the response. Retrying with the original idempotency key recovers that order. Reusing the key with a different body returns 409. SQL queries independently verify the ledger, and an outbox trigger deliberately aborts persistence to prove rollback.

## Evidence that can disagree

The browser table contains explicit expected actions; it does not call the application's state resolver. API checks compare the complete state before and after a rejection. Integration checks read SQL directly rather than trusting the debug state endpoint. Three selected mutation experiments deliberately break zero-value filtering, repeated credit grants and preview expiry; their targeted checks fail.

These are complementary oracles, not a proof of complete correctness. The rules themselves are synthetic decisions. A mistaken interpretation shared across layers would still need review against that contract.

## A real CI correction

The first repository run exposed two test-data mistakes after the synthetic policies changed: the load member's topic list omitted a valid workload topic, and one checkout assertion expected a semantic state name in the quantity query. The first caused legitimate 403 responses; the second contradicted the correct `qty=3` navigation.

The correction derives load eligibility from the generated catalog, adds three workload-invariant tests, restores the literal quantity expectation and includes the pytest marker configuration in the exported project. Tests were rerun without adding automatic retries or weakening the application rules. The verification page links the actual run and its tested commit.

## Limits and next experiments

SQLite transactions and persistence are real. Payments, media and provider delivery are local simulations. The identity cookie belongs to a test harness. Useful next experiments would cover distinct users competing for the last seat, provider reconciliation, production authentication and a separately hosted load generator. They are outside the delivered acceptance scope.
