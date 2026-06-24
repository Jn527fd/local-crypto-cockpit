# Crypto Tracker Upgrade Plan

## 1. Overall Project Goal

Upgrade this 3-year-old cryptocurrency tracker into a self-contained, locally hosted Docker web application.

The finished app should let a user open a browser on the local machine or local network, choose a cryptocurrency coin, configure the refresh interval, view current and recent price data, see basic model predictions, make up/down guesses, compare human accuracy against model accuracy, and play a temporary fake trading game against a simple model-controlled opponent.

The project should remain simple, readable, and testable at every stage. The upgrade should happen incrementally instead of as one large rewrite.

## 2. Intended Final Architecture

The intended final architecture is a small local web app with one backend service and a lightweight browser UI.

- Backend: Python web service, likely Flask or FastAPI, running inside Docker.
- Frontend: Server-rendered HTML plus minimal JavaScript, or a small static frontend served by the backend.
- Price data service: A backend module that fetches cryptocurrency data from CoinGecko, normalizes responses, handles API errors, and caches recent prices.
- Storage: Local lightweight persistence, likely SQLite or simple JSON files at first, for guesses, prediction outcomes, and game-independent history.
- Models: Simple, modular Python prediction code:
  - A basic LSTM model for near-future price value or movement prediction.
  - A simple up/down classifier for directional guesses.
  - Fallback behavior when there is not enough historical data.
- Game state: In-memory state for active trading games, reset when the user stops the game.
- Docker: Dockerfile and docker-compose.yml for local hosting and repeatable setup.

The app should avoid unnecessary external services. External configuration, if needed, should use environment variables. No secrets should be committed.

## 3. Development Phases

### Phase 1: Project Audit and Setup

Current repository structure:

- `README.md`: Existing project overview for the original command-line tracker.
- `requirements.txt`: Existing Python dependency list. It currently includes third-party packages and standard-library modules.
- `crypto_data_collector.py`: Original command-line entry point. It asks for coin names, fetches CoinGecko prices, prints refreshed prices, writes `prices.csv`, or launches the visualizer.
- `crypto_price_visualizer.py`: Original Matplotlib live chart script. It receives selected coins from the collector, fetches prices, and animates recent price movement.
- `stockPrediction.ipynb`: Experimental notebook for fetching crypto history, training a small PyTorch LSTM, plotting predictions, and making a next-price prediction.
- No `.git` repository is currently detected in this folder.
- No Docker, web framework, backend package, tests, or persistent app storage are currently present.

Current language and tooling:

- Language: Python.
- Current app style: Command-line scripts plus Jupyter notebook.
- Current data source: CoinGecko API for live crypto prices and coin metadata; Yahoo Finance download URL inside the notebook for historical data.
- Current visualization: Matplotlib.
- Current model experiment: PyTorch LSTM in the notebook.
- Current local environment issue: `python` is not available on PATH in the inspected environment, and `py` defaults to Python 2.7. The upgraded Docker flow should remove this local Python dependency for normal use.

Phase 1 deliverables:

- Create `AGENTS.md`.
- Update README with the phased plan and current local instructions.
- Do not change application runtime behavior yet.

### Phase 2: Docker Baseline

- Add `Dockerfile`.
- Add `docker-compose.yml`.
- Make the existing project runnable or inspectable inside Docker.
- Add a basic health check or smoke test command.
- Keep the old scripts intact unless a tiny compatibility change is required.

Phase 2 verification command:

```bash
docker compose run --rm app
```

### Phase 3: Web UI Baseline

- Add a simple local web page.
- Add coin selection.
- Add refresh interval setting.
- Show current price and status.
- Ensure the app runs in Docker.

Phase 3 verification commands:

```bash
python -m py_compile app.py scripts/smoke_check.py crypto_data_collector.py crypto_price_visualizer.py
node --check static/app.js
```

### Phase 4: Price Data Service

- Extract price-fetching logic into a clean backend service module.
- Normalize CoinGecko IDs, names, and symbols.
- Cache/store recent prices.
- Add tests for formatting and error handling.
- Ensure API failures return clear errors instead of crashing the app.

Phase 4 verification command:

```bash
python -m unittest discover -s tests
```

### Phase 5: Charts and Live Refresh

- Show recent price history on a chart.
- Update the browser using the configured refresh interval.
- Keep frontend/backend communication simple, likely JSON endpoints polled by JavaScript.

Phase 5 verification commands:

```bash
python -m unittest discover -s tests
node --check static/app.js
```

### Phase 6: Basic Prediction Models

- Add a simple LSTM model module.
- Add a simple up/down classifier module.
- Keep model training/inference small and testable.
- Display fallback messages when not enough price history exists.

Phase 6 verification commands:

```bash
python -m unittest discover -s tests
node --check static/app.js
```

### Phase 7: Human Guessing and Accuracy Tracking

- Let users guess up or down.
- Store guesses and later outcomes.
- Store model/classifier predictions and outcomes.
- Display user accuracy versus model/classifier accuracy.

Phase 7 verification commands:

```bash
python -m unittest discover -s tests
node --check static/app.js
```

### Phase 8: Trading Game

- Add Start and Stop game controls.
- Reset temporary game data when Stop is pressed.
- Let user buy and sell fake coins.
- Track fake cash, holdings, current value, and profit/loss.
- Add a simple model-controlled opponent strategy.
- Support configurable starting cash and/or coin holdings.

Phase 8 verification commands:

```bash
python -m unittest discover -s tests
node --check static/app.js
```

### Phase 9: Settings and Polish

- Add settings for starting cash, starting coins, and refresh interval.
- Improve errors, empty states, and UI clarity.
- Update README and `AGENTS.md` with final status.

Phase 9 verification commands:

```bash
python -m unittest discover -s tests
node --check static/app.js
python -m py_compile app.py crypto_tracker/accuracy.py crypto_tracker/game.py crypto_tracker/prediction.py crypto_tracker/price_service.py scripts/smoke_check.py
```

## 4. Testing Strategy For Each Phase

### Phase 1

- Verify `AGENTS.md` exists and accurately describes the current repository and upgrade plan.
- Verify README instructions are still truthful after any README update.

### Phase 2

- Build the Docker image.
- Run the container with Docker Compose.
- Run a smoke test or health check command inside the container.

### Phase 3

- Open the local web page in a browser.
- Verify the page loads from Docker.
- Verify coin and refresh interval controls render.
- Verify the current-price endpoint can return a successful response or a readable API error.

### Phase 4

- Add unit tests for price response normalization.
- Add unit tests for API failure handling.
- Add tests for recent price cache behavior.

### Phase 5

- Verify chart data endpoint returns ordered recent price points.
- Verify the browser updates without a full page reload.
- Manually test at two refresh intervals.

### Phase 6

- Add tests for model fallback behavior with too little data.
- Add tests for output shape/type from the LSTM prediction path.
- Add tests for the up/down classifier output.

### Phase 7

- Add tests for guess storage.
- Add tests for outcome resolution.
- Add tests for accuracy calculation.

### Phase 8

- Add tests for game start, stop, and reset.
- Add tests for buy and sell calculations.
- Add tests for user and model portfolio valuation.

### Phase 9

- Run the full test suite.
- Rebuild and run Docker Compose.
- Perform a browser smoke test of the complete user flow.

## 5. How To Run The Project Locally

Current pre-upgrade state:

- The original project is intended to run as Python scripts.
- A typical original command would be:

```bash
python crypto_data_collector.py
```

However, the inspected local environment does not currently have a Python 3 executable available as `python`, so the original command may not work without installing Python 3 and dependencies first.

Docker baseline flow:

```bash
docker compose up --build
```

Then open the app in a browser at:

```text
http://localhost:8000
```

For access from another device on the same local network, use the host machine's local IP address:

```text
http://<local-ip-address>:8000
```

Port `8000` is mapped in `docker-compose.yml` for the Flask web service.

## 6. What Is Already Completed And What Remains

Already completed in the old project:

- Command-line collection of selected cryptocurrency prices from CoinGecko.
- Repeated price display every 15 seconds.
- Writing collected price rows to `prices.csv`.
- Matplotlib animated visualization for selected coins.
- Experimental PyTorch LSTM notebook for historical price prediction.
- Basic README describing the original phase-one tracker.

Completed during the upgrade:

- `AGENTS.md` progress ledger.
- Docker baseline with `Dockerfile`, `docker-compose.yml`, `.dockerignore`, and smoke script.
- Flask web entry point with `/`, `/health`, and `/api/price`.
- Browser UI with coin selection, refresh interval, current price, status, and recent update list.
- Price service module with CoinGecko response normalization, API error wrapping, and recent price cache.
- `/api/history` endpoint for cached recent prices.
- Unit tests for price-service validation, formatting, cache behavior, and network-error wrapping.
- Canvas price-history chart fed by `/api/history`.
- Basic LSTM-style recurrent price predictor.
- Simple up/down momentum classifier.
- `/api/prediction` endpoint and prediction panel in the browser UI.
- User up/down guessing controls.
- In-memory user/model guess records and outcome resolution.
- `/api/guess` and `/api/accuracy` endpoints.
- Accuracy panel comparing user accuracy with classifier/model accuracy.
- In-memory trading game with Start/Stop reset behavior.
- User buy/sell actions and model opponent strategy.
- `/api/game`, `/api/game/start`, `/api/game/stop`, `/api/game/buy`, and `/api/game/sell` endpoints.
- Trading game UI with configurable starting cash and coins.
- Environment-configurable defaults for refresh interval, starting cash, and starting coins.
- README updated with current features, Docker commands, configuration, and test commands.
- Phase 1-5 upgrade pass from `upgrades.md`:
  - SQLite persistence for price history, model predictions, user guesses, classifier outcomes, and completed game sessions.
  - Docker named volume for `/app/data`.
  - Searchable CoinGecko coin directory using canonical CoinGecko IDs.
  - Historical market-chart backfill with idempotent storage.
  - Multi-range chart controls for Live, 1H, 1D, 7D, and 30D.
  - Stored model evaluation metrics for classifier accuracy, LSTM error, confidence, and recent outcomes.
- Phase 6-10 upgrade pass from `upgrades.md`:
  - Trainable PyTorch LSTM module with saved per-coin weights and graceful fallback when PyTorch or trained weights are unavailable.
  - Backtesting engine and UI panel for replaying strategy performance over stored historical prices.
  - Strategy selector shared by backtests and the trading-game model opponent.
  - Persistent watchlist for compact multi-coin tracking while the main chart remains focused on one selected coin.
  - Local alert rules for price thresholds, percent moves, and classifier-direction flips.
  - Triggered alert event storage, event clearing, and optional browser notifications.

Known limitations and future improvements:

- Docker build/run could not be verified in this environment because `docker` is not installed or not on PATH.
- Active in-memory caches and active game state reset when the app restarts, but price history, predictions, guesses, classifier outcomes, and completed game sessions are persisted in SQLite.
- The LSTM predictor now has a real PyTorch training path, but it remains intentionally small and experimental.
- Coin search depends on CoinGecko availability for first-time full synchronization, then falls back to cached local results.
- Watchlist polling can increase CoinGecko request volume if many coins are saved with a very short refresh interval.
- Alerts are evaluated only while the local app is running and polling prices.
- The original command-line scripts and notebook are preserved as legacy artifacts.

## 7. Assumptions Made While Upgrading

- The upgraded app should remain Python-based because the existing scripts and notebook are Python.
- Docker should be the primary supported runtime so users do not need to install Python packages manually.
- CoinGecko can remain the default public market data source.
- No API key is required for the initial CoinGecko integration, but future API keys or service URLs should be configured through environment variables.
- The first web version should favor a simple backend-rendered or static frontend instead of a large JavaScript framework.
- SQLite or JSON-backed local persistence is sufficient for early guess and prediction tracking.
- The trading game state can be in memory at first and reset on Stop, as requested.
- Prediction features should be basic, transparent, and defensive rather than optimized for financial accuracy.
- The app is for local educational use and should not present predictions or game output as financial advice.
- Local profiles are display-name-only convenience profiles, not security boundaries.

## Progress Log

- `AGENTS.md` created as the project source of truth.
- Phase 1 completed.
- README updated with current repository notes, pre-Docker usage, intended Docker usage, and phase summary.
- Phase 2 completed.
- Added `Dockerfile`, `docker-compose.yml`, `.dockerignore`, and `scripts/smoke_check.py`.
- Cleaned `requirements.txt` so Docker installs only third-party runtime dependencies for the legacy scripts.
- Local compile-only verification passed with the bundled Python runtime.
- Docker verification could not be executed in the current environment because `docker` is not installed or not on PATH.
- Phase 3 completed.
- Added Flask web app, local browser UI, `/health`, and current price endpoint.
- Updated Docker/Compose default command to run the web app on port `8000`.
- Verified Python syntax with the bundled Python runtime and JavaScript syntax with bundled Node.
- Phase 4 completed.
- Refactored CoinGecko price logic into `crypto_tracker/price_service.py`.
- Added in-memory recent price cache and `/api/history`.
- Added `tests/test_price_service.py`.
- Verified Phase 4 with `python -m unittest discover -s tests`: 7 tests passed.
- Phase 5 completed.
- Added browser canvas chart for recent price history.
- Added test coverage for ordered history retrieval.
- Verified Phase 5 with `python -m unittest discover -s tests`: 8 tests passed.
- Verified chart JavaScript with `node --check static/app.js`.
- Phase 6 completed.
- Added `crypto_tracker/prediction.py` with a basic LSTM-style recurrent predictor and momentum classifier.
- Added `/api/prediction` and browser prediction display.
- Added `tests/test_prediction.py`.
- Verified Phase 6 with `python -m unittest discover -s tests`: 13 tests passed.
- Verified prediction JavaScript with `node --check static/app.js`.
- Phase 7 completed.
- Added `crypto_tracker/accuracy.py` for guess storage, outcome resolution, and score summaries.
- Added `/api/guess` and `/api/accuracy`.
- Added browser guessing controls and user/model accuracy display.
- Added `tests/test_accuracy.py`.
- Verified Phase 7 with `python -m unittest discover -s tests`: 18 tests passed.
- Verified guessing JavaScript with `node --check static/app.js`.
- Phase 8 completed.
- Added `crypto_tracker/game.py` with resettable in-memory game state, user trades, portfolio valuation, and model opponent actions.
- Added trading game API routes and browser controls.
- Added `tests/test_game.py`.
- Verified Phase 8 with `python -m unittest discover -s tests`: 24 tests passed.
- Verified trading game JavaScript with `node --check static/app.js`.
- Phase 9 completed.
- Added environment-configurable defaults for `DEFAULT_REFRESH_SECONDS`, `DEFAULT_STARTING_CASH`, and `DEFAULT_STARTING_COINS`.
- Updated README and `AGENTS.md` with final current status.
- Final verification passed with `python -m unittest discover -s tests`: 24 tests passed.
- Final JavaScript syntax verification passed with `node --check static/app.js`.
- Final Python compile verification passed with the bundled Python runtime.
- Approved Phase 1-5 upgrade pass completed.
- Added `crypto_tracker/storage.py`, `crypto_tracker/coin_directory.py`, and `crypto_tracker/market_history.py`.
- Added SQLite schema initialization with uniqueness constraints and indexes.
- Added `/api/coins` and `/api/model-metrics`; upgraded `/api/history` with range-aware historical backfill.
- Added searchable coin picker, chart range controls, chart tooltip, and model evaluation dashboard.
- Updated Docker Compose with persistent `/app/data` volume and `CRYPTO_TRACKER_DB_PATH`.
- Final Phase 1-5 verification passed with `python -m unittest discover -s tests`: 38 tests passed.
- Final JavaScript syntax verification passed with `node --check static/app.js`.
- Final Python compile verification passed with the bundled Python runtime.
- Approved Phase 6-10 upgrade pass completed.
- Phase 6 completed.
- Added `crypto_tracker/models/lstm.py` with a small PyTorch LSTM training pipeline, saved per-coin model metadata, and fallback prediction behavior.
- Added `/api/lstm/train` and browser training controls.
- Verified Phase 6 with `python -m unittest discover -s tests`: 43 tests passed.
- Verified Phase 6 JavaScript with `node --check static/app.js`.
- Verified Phase 6 Python compilation with the bundled Python runtime.
- Phase 7 completed.
- Added `crypto_tracker/backtesting.py`, `/api/backtest`, and a browser backtesting panel.
- Verified Phase 7 with `python -m unittest discover -s tests`: 46 tests passed.
- Verified Phase 7 JavaScript with `node --check static/app.js`.
- Verified Phase 7 Python compilation with the bundled Python runtime.
- Phase 8 completed.
- Added `crypto_tracker/strategies.py`, `/api/strategies`, strategy persistence on game sessions, and strategy controls for backtests and the model opponent.
- Verified Phase 8 with `python -m unittest discover -s tests`: 53 tests passed.
- Verified Phase 8 JavaScript with `node --check static/app.js`.
- Verified Phase 8 Python compilation with the bundled Python runtime.
- Phase 9 completed.
- Added persistent watchlist storage, `/api/watchlist`, `/api/watchlist/prices`, watchlist UI controls, and compact multi-coin price rows.
- Verified Phase 9 with `python -m unittest discover -s tests`: 56 tests passed.
- Verified Phase 9 JavaScript with `node --check static/app.js`.
- Verified Phase 9 Python compilation with the bundled Python runtime.
- Phase 10 completed.
- Added `crypto_tracker/alerts.py`, alert rule/event persistence, alert API routes, alert UI controls, event clearing, and optional browser notifications.
- Verified Phase 10 with `python -m unittest discover -s tests`: 62 tests passed.
- Verified Phase 10 JavaScript with `node --check static/app.js`.
- Verified Phase 10 Python compilation with the bundled Python runtime.
- Approved Phase 11-15 upgrade pass completed.
- Phase 11 completed.
- Added current-price TTL caching, retry/backoff, per-coin request throttling, stale fallback responses, stale UI status, and environment settings.
- Verified Phase 11 with `python -m unittest discover -s tests`: 67 tests passed.
- Verified Phase 11 JavaScript with `node --check static/app.js`.
- Verified Phase 11 Python compilation with the bundled Python runtime.
- Phase 12 completed.
- Added tabbed Track, Predict, Backtest, Guess, and Game sections with keyboard navigation and clearer empty states.
- Verified Phase 12 with `python -m unittest discover -s tests`: 69 tests passed.
- Verified Phase 12 JavaScript with `node --check static/app.js`.
- Verified Phase 12 Python compilation with the bundled Python runtime.
- Phase 13 completed.
- Added `crypto_tracker/exporting.py`, CSV export endpoints, Markdown report endpoint, and browser download links.
- Verified Phase 13 with `python -m unittest discover -s tests`: 73 tests passed.
- Verified Phase 13 JavaScript with `node --check static/app.js`.
- Verified Phase 13 Python compilation with the bundled Python runtime.
- Phase 14 completed.
- Added local profiles, profile settings, profile-scoped guesses/game sessions, profile UI controls, and profile-aware exports/reports.
- Verified Phase 14 with `python -m unittest discover -s tests`: 76 tests passed.
- Verified Phase 14 JavaScript with `node --check static/app.js`.
- Verified Phase 14 Python compilation with the bundled Python runtime.
- Phase 15 completed.
- Added `Makefile`, `scripts/quality_check.py`, `ruff.toml`, GitHub Actions CI, and `docs/architecture.md`.
- Verified Phase 15 with `python -m unittest discover -s tests`: 79 tests passed.
- Verified Phase 15 JavaScript with `node --check static/app.js`.
- Verified Phase 15 Python compilation with the bundled Python runtime.
- Verified the local quality gate with `python scripts/quality_check.py`; Ruff was skipped in the bundled environment because the module is not installed there.
- The `upgrades.md` plan is now complete through Phase 15; no later phases exist in that file.
- Created `production_upgrade_plan.md` with the whole-project review and 20-phase production release roadmap.
- Production upgrade Phase 1 completed.
- Converted the Flask backend to `create_app(config, dependencies)` with injectable store, services, model path, and game state.
- Verified Phase 1 with temporary SQLite app-factory tests and the local quality gate.
- Production upgrade Phase 2 completed.
- Added fixture-backed Flask endpoint integration tests with fake coin, price, and market-history services.
- Verified Phase 2 with the full quality gate: 84 tests passed when Flask is available.
- Production upgrade Phase 3 completed.
- Added profile-scoped portfolio holdings, portfolio transaction history, and portfolio summary math.
- Added the portfolio cockpit UI with manual holding entry, allocation, value, profit/loss, watchlist, and alert summary panels.
- Verified Phase 3 with the full quality gate: 91 tests passed when Flask is available.
- Production upgrade Phase 4 completed.
- Added richer chart payloads with min/max/change summaries, volume placeholders, alert/prediction overlays, and comparison series.
- Upgraded the canvas chart with animation, crosshair inspection, zoom controls, a range scrubber, annotations, and comparison lines.
- Verified Phase 4 with the full quality gate: 96 tests passed when Flask is available.
- Production upgrade Phase 5 completed.
- Added deterministic local market briefings with price, trend, risk, alert, and model-confidence sections.
- Added `/api/briefing`, the `briefings` SQLite cache table, and a Track-tab market briefing card that fetches separately from price polling.
- Verified Phase 5 with the full quality gate: 100 unit/static/integration tests passed, 3 Playwright browser tests passed, Ruff passed, Mypy passed, JavaScript validation passed, local smoke passed, and Docker build/smoke/runtime health checks passed.
