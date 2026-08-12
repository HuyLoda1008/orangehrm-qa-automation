.PHONY: help setup test test-smoke test-regression test-headed rerun-failed lint typecheck format-check k6-login k6-create-employee

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "%-18s %s\n", $$1, $$2}'

setup: ## Create venv, install deps + Playwright browsers
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
	.venv/bin/playwright install --with-deps chromium

test: ## Full suite, headless
	pytest --browser chromium

test-smoke: ## Fast subset, tagged smoke
	pytest -m smoke --browser chromium

test-regression: ## Broader coverage, tagged regression
	pytest -m regression --browser chromium

test-headed: ## Full suite, headed (local debugging)
	pytest --headed --browser chromium

rerun-failed: ## Re-run only what failed last run (reports/failed_tests.log)
	@test -s reports/failed_tests.log || (echo "No reports/failed_tests.log -- run a suite first" && exit 1)
	pytest -k "$$(cat reports/failed_tests.log)" --browser chromium

lint: ## ruff check + POM-boundary enforcement
	ruff check .
	python scripts/check_pom_boundary.py

typecheck: ## mypy --strict (application code; see pyproject.toml for tests/ note)
	mypy .

format-check: ## ruff format --check
	ruff format --check .

k6-login: ## Run the K6 login performance test locally
	K6_WEB_DASHBOARD=true K6_WEB_DASHBOARD_EXPORT=reports/k6/login-report.html \
		k6 run --summary-export=reports/k6/login-summary.json k6/login_test.js

k6-create-employee: ## Run the K6 employee-creation performance test locally
	K6_WEB_DASHBOARD=true K6_WEB_DASHBOARD_EXPORT=reports/k6/create-employee-report.html \
		k6 run --summary-export=reports/k6/create-employee-summary.json k6/create_employee_test.js
