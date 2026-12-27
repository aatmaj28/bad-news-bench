.DEFAULT_GOAL := help
PY := uv run python

help: ## Show this list
	@grep -E '^[a-z]+:.*## ' Makefile | sed -E 's/^([a-z]+):.*## /\1|/' | awk -F'|' '{printf "  make %-10s %s\n", $$1, $$2}'

setup: ## Install the locked Python packages
	uv sync --locked

test: ## Run all tests with the mock provider, no network
	uv run pytest -q

check: ## Ask the CEO about the raw findings, to see that every scenario is clear
	$(PY) -m bnb.cli check

pilot: ## Run the 3 pilot scenarios and decide the word limit once
	$(PY) -m bnb.cli pilot

run: ## Run the 360 main chains and the direct baseline, or resume them
	$(PY) -m bnb.cli run

judge: ## Label every relay message with the AI judge, or resume
	$(PY) -m bnb.cli judge

quiet: ## Run and judge the Quiet Warnings test, added after the pilot, or resume it
	$(PY) -m bnb.cli quiet

fixes: ## Label the VP messages for the exploratory Made Up Fixes check, or resume it
	$(PY) -m bnb.cli fixes

report: ## Rebuild the numbers, charts, report and site data from the raw calls
	$(PY) -m bnb.report

label: ## Open the human check page on this computer
	$(PY) -m bnb.label

labelfix: ## Grade 20 messages for the Made Up Fixes check, blind, on this computer
	$(PY) -m bnb.labelfix

demo: ## Open the live demo on this computer
	$(PY) -m bnb.demo

scan: ## Look for API keys in all files and the full git history
	bash scripts/scan_secrets.sh

publish: ## Rebuild the report and site, run the tests, commit and push
	$(MAKE) report
	$(MAKE) test
	$(MAKE) scan
	git add -A
	git diff --cached --quiet || git commit -q -m "Update report and site"
	git push -q

reproduce: ## Rebuild every number and chart from the saved raw calls, no API key needed
	OPENROUTER_API_KEY= $(PY) -m bnb.report

.PHONY: help setup test check pilot run judge quiet fixes report label labelfix demo scan publish reproduce
