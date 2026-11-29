# Convenience commands. On Windows run the underlying commands directly (see README).
PYTHON ?= python
BROWSER ?= chromium
MARKERS ?= not wip

.PHONY: help install browsers services seed test smoke parallel report open-report lint format demo clean

help:            ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

install:         ## Install Python dependencies (incl. dev tools)
	$(PYTHON) -m pip install -r requirements-dev.txt

browsers:        ## Download Playwright browsers
	$(PYTHON) -m playwright install --with-deps chromium firefox webkit

services:        ## Start Redis + PostgreSQL in Docker (optional - SQLite is the default DB)
	docker compose up -d

seed:            ## Seed the database and Redis
	$(PYTHON) scripts/seed_test_data.py

test:            ## Run all scenarios (BROWSER=firefox MARKERS="smoke" make test)
	$(PYTHON) -m pytest --browser $(BROWSER) -m "$(MARKERS)"

smoke:           ## Run the smoke suite
	$(PYTHON) -m pytest --browser $(BROWSER) -m smoke

parallel:        ## Run all scenarios on all CPU cores
	$(PYTHON) -m pytest --browser $(BROWSER) -n auto -m "$(MARKERS)"

report:          ## Build the Allure HTML report from reports/allure-results
	allure generate reports/allure-results --clean -o reports/allure-report

open-report:     ## Serve the Allure report in a browser
	allure open reports/allure-report

lint:            ## Static checks
	ruff check . && ruff format --check .

format:          ## Auto-format the code
	ruff format . && ruff check . --fix

demo:            ## Run the demo shop on http://127.0.0.1:5000
	$(PYTHON) -m demo_app

clean:           ## Remove generated reports and caches
	rm -rf reports .pytest_cache test_data/database/test_data.db
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
