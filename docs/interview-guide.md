# Project discussion guide

This repository is a self-contained QA lab with fictional policies. Original workplace requirements, numbering, source wording and private references are excluded.

Use the chain **risk → rule → independent expectation → evidence**. Useful walkthroughs include checkout recovery after a lost response, concurrent credit requests, the exact 48-hour preview boundary, SQLite rollback when the outbox fails, and the distinction between false and numeric zero.

Explain these distinctions clearly:

- Parallel independent tests versus competing requests for the same identity.
- A per-instance RLock versus SQLite transaction serialization across application instances.
- Browser time versus the server's business clock.
- A local outbox intent versus delivery by a real provider.
- Parametrized test counts versus requirement coverage.

Describe personal contributions and executed results accurately. Payment, the text-based player and provider delivery are simulations. The three selected mutation experiments demonstrate sensitivity to those regressions, not a whole-project mutation score. Sanitization covers source files, fixtures and retained artifacts; repository visibility alone does not establish that boundary.
