# Learnova QA Lab

> **Portfolio demo / Демонстрационный проект для портфолио**
>
> This portfolio demo adapts practical QA scenarios to a fictional platform with synthetic requirements and test data. Original workplace documents, confidential customer or production data, internal links, original screenshots and production application code are excluded.
>
> Это демонстрационный проект для QA-портфолио: практические сценарии адаптированы под вымышленный стенд с синтетическими требованиями и данными. Исходные рабочие документы, конфиденциальные клиентские и производственные данные, внутренние ссылки, оригинальные скриншоты и код рабочей системы не включены.

The lab covers workshop booking and digital-resource access. See the [data and confidentiality boundary](docs/privacy.md).

The useful review path is **risk → rule → oracle → evidence**: start with [lab rules](docs/lab-rules.md), [retry/concurrency tests](tests/api/test_resilience.py), [SQL rollback checks](tests/integration/test_database.py) and [verification](docs/verification.md). A short [case study](docs/case-study.md) explains the failure oracles and an actual CI correction.

## Run

Python 3.12; Linux/macOS for the full functional and gunicorn load workflow.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check_portfolio.py
python -m pytest -m 'unit or api or integration' -n 4
python -m playwright install chromium
python -m pytest -m 'not unit and not api and not integration' -n 4 --tracing retain-on-failure --screenshot only-on-failure
python -m app.demo
# Open http://127.0.0.1:5005/demo
```

On Linux CI install browsers with `--with-deps`. Windows users can run the functional suite with the appropriate venv activation; gunicorn load scripts require Linux/macOS.

Reviewer routes: `/demo?scenario=member`, `/demo?scenario=app`, `/demo?scenario=online-free`, `/demo?scenario=online-credits`. Each creates a fresh synthetic identity. Test routes are explicitly enabled by the demo CLI and off in ordinary `create_app()`.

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

The inventory contains **493 parametrized test instances**: 111 unit, 96 API, 12 integration and 274 UI-layer checks. Two UI table guards do not launch a browser. These counts are not a requirement-coverage percentage. [Inventory](docs/test-inventory.json) and trace links are validated against collection.

Payment, media, attendee-profile persistence and provider delivery are simulations. SQLite storage/transactions are real. App-specific purchase rules are simulated in web pages, not an installed/offline application. Production authentication, tax, real FX and distributed capacity are out of scope. [Scope and decisions](docs/strategy.md) explain the limits.

## CI and evidence

The workflows run fast checks, Chromium, focused Firefox/WebKit, three independent UI stability runs and a functional load smoke. Longer Locust profiles run manually or nightly. Actions are pinned to verified commits; Python packages use an exact version resolution.

[Successful GitHub run](https://github.com/dorozhinskayaqa/learnova-qa-portfolio/actions/runs/43000402926): 219 fast checks, 274 Chromium checks, 4 Firefox/WebKit checks and 86 checks in each of three independent repeats. The functional load smoke also passed. [Verification](docs/verification.md) records the tested commit, retained XMLs, local load measurements and limitations.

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
