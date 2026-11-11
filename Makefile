.PHONY: setup fast ui smoke check demo load
setup:
	python -m pip install -r requirements.txt
	python -m playwright install chromium
check:
	python scripts/check_portfolio.py
fast:
	python -m pytest -m 'unit or api or integration' -n 4
ui:
	python -m pytest -m 'not unit and not api and not integration' -n 4 --tracing retain-on-failure --screenshot only-on-failure
smoke:
	python -m pytest -m smoke
load:
	python scripts/run_load.py smoke
demo:
	python -m app.demo
