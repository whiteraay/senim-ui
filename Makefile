PYTHON ?= python

.PHONY: all prices registry-report data validate-data train predict evaluate test run

all: prices registry-report data validate-data train predict evaluate test

prices:
	$(PYTHON) scripts/build_market_prices.py

registry-report:
	$(PYTHON) scripts/registry_report.py

data:
	$(PYTHON) scripts/build_dataset.py

validate-data:
	$(PYTHON) scripts/validate_dataset.py

train:
	$(PYTHON) scripts/train_classifier.py

predict:
	$(PYTHON) -m adal check --listings data/listings_val.jsonl --registry data/registry.csv --prices data/market_prices.csv --out outputs/predictions_val.jsonl

evaluate:
	$(PYTHON) scripts/evaluate.py

test:
	$(PYTHON) -m pytest

run:
	$(PYTHON) -m uvicorn app.main:app --host 0.0.0.0 --port 8000
