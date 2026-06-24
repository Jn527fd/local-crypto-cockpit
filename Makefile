.PHONY: test js-check compile lint format format-check browser-install browser-test quality run docker-build docker-smoke

PYTHON ?= python
NODE ?= node

test:
	$(PYTHON) -m unittest discover -s tests

js-check:
	$(NODE) --check static/app.js

compile:
	$(PYTHON) -m py_compile app.py crypto_tracker/accuracy.py crypto_tracker/alerts.py crypto_tracker/backtesting.py crypto_tracker/briefing.py crypto_tracker/charting.py crypto_tracker/coin_directory.py crypto_tracker/exporting.py crypto_tracker/game.py crypto_tracker/market_history.py crypto_tracker/models/lstm.py crypto_tracker/prediction.py crypto_tracker/portfolio.py crypto_tracker/price_service.py crypto_tracker/storage.py crypto_tracker/strategies.py crypto_tracker/watchlist.py scripts/smoke_check.py crypto_data_collector.py crypto_price_visualizer.py

lint:
	$(PYTHON) -m ruff check .

format:
	$(PYTHON) -m ruff format .

format-check:
	$(PYTHON) -m ruff format --check .

browser-install:
	$(PYTHON) -m playwright install chromium

browser-test:
	$(PYTHON) -m unittest discover -s tests_browser

quality:
	$(PYTHON) scripts/quality_check.py

run:
	$(PYTHON) app.py

docker-build:
	docker compose build

docker-smoke:
	docker compose run --rm app python scripts/smoke_check.py
