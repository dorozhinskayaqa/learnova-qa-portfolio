# Learnova QA Lab

> **Portfolio demo**
>
> This portfolio demo adapts practical QA scenarios to a fictional platform with synthetic requirements and test data. Original workplace documents, confidential customer or production data, internal links, original screenshots and production application code are excluded.

The lab covers workshop booking and digital-resource access. See the [data and confidentiality boundary](docs/privacy.md).

The useful review path is **risk → rule → oracle → evidence**: start with [lab rules](docs/lab-rules.md), [retry/concurrency tests](tests/api/test_resilience.py), [SQL rollback checks](tests/integration/test_database.py) and [verification](docs/verification.md). A short [case study](docs/case-study.md) explains the failure oracles and an actual CI correction.

## Try the demo

Python 3.12; Linux/macOS for the full functional and gunicorn load workflow.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m app.demo
```

Keep that terminal running and open **http://127.0.0.1:5005/**. In explicit demo mode, the root address creates a fresh synthetic session when the cookie is missing, unknown or expired. An existing session opens the catalog without resetting its state. Stop the server with Ctrl+C.

The `/demo` route deliberately starts a new scenario. If `/demo` returns 404, stop the current server and start it with `python -m app.demo`, which explicitly enables the demo routes. Ordinary `create_app()` keeps those routes disabled.

Reviewer routes: `/demo?scenario=member`, `/demo?scenario=app`, `/demo?scenario=online-free`, `/demo?scenario=online-credits`. Each creates a fresh synthetic identity.

## Run the checks

Run these commands in another terminal with the same virtual environment activated:

```bash
python scripts/check_portfolio.py
python -m pytest -m 'unit or api or integration' -n 4
python -m playwright install chromium
python -m pytest -m 'not unit and not api and not integration' -n 4 --tracing retain-on-failure --screenshot only-on-failure
```

On Linux CI install browsers with `--with-deps`. Windows users can run the functional suite with the appropriate venv activation; gunicorn load scripts require Linux/macOS.

## Visual design

An original industrial interface inspired by the visual direction of [Terminal Industries](https://terminal-industries.com/): forest green, pale surfaces, a lime accent, large typography and grouped cards. Illustrations are local, original SVG assets. [Design and test contracts](docs/design-system.md) describe the responsive layout and regression safeguards.

![Learnova industrial catalog](docs/images/catalog-desktop.jpg)

## Engineering evidence

| Skill | Where to inspect |
| --- | --- |
| Requirement decisions and traceability | [Lab rules](docs/lab-rules.md), [traceability](docs/traceability.md) |
| Boundaries, types and state transitions | [Unit](tests/unit/), [API](tests/api/), [selected cases](docs/manual-cases.md) |
| Concurrent requests and safe retries | [HTTP tests](tests/api/test_resilience.py), [lost-response browser scenario](tests/ui/test_resilience_and_accessibility.py) |
| Real persistence and atomic failure | [SQLite JOIN, constraints, reopen and trigger injection](tests/integration/test_database.py) |
| Response contracts | [OpenAPI](docs/openapi.json), [contract checks](tests/api/test_contract.py) |
| Browser interaction | Page Objects, semantic locators, mobile emulation, focus and keyboard tabs |
| Performance methodology | Separate functional smoke, latency gate and explicit insufficient-data status |
| Regression sensitivity | [Three selected mutation experiments](scripts/mutation_smoke.py), not a global mutation score |

The inventory contains **501 parametrized test instances**: 111 unit, 96 API, 17 integration and 277 UI-layer checks. Two UI table guards do not launch a browser. These counts are not a requirement-coverage percentage. [Inventory](docs/test-inventory.json) and trace links are validated against collection.

Payment, media, attendee-profile persistence and provider delivery are simulations. SQLite storage/transactions are real. App-specific purchase rules are simulated in web pages, not an installed/offline application. Production authentication, tax, real FX and distributed capacity are out of scope. [Scope and decisions](docs/strategy.md) explain the limits.

## CI and evidence

The workflows run fast checks, Chromium, focused Firefox/WebKit, three independent UI stability runs and a functional load smoke. Longer Locust profiles run manually or nightly. Actions are pinned to verified commits; Python packages use an exact version resolution.

[GitHub Actions](https://github.com/dorozhinskayaqa/learnova-qa-portfolio/actions/workflows/tests.yml) records the current run history. [Verification](docs/verification.md) separates the retained 11 November baseline from subsequent fixes, and records tested commits, retained XMLs, local load measurements and limitations.

Useful commands:

```bash
python -m pytest -m smoke
python -m pytest -m 'pinned or resilience' -n 4
python -m playwright install firefox webkit
python -m pytest -m cross_browser --browser firefox --browser webkit
python scripts/mutation_smoke.py
python scripts/run_load.py smoke
python scripts/run_load.py load
```
