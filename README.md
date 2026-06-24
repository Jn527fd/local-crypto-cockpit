# Local Crypto Cockpit

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Flask](https://img.shields.io/badge/backend-Flask-black.svg)
![Docker](https://img.shields.io/badge/runtime-Docker-2496ED.svg)
![SQLite](https://img.shields.io/badge/storage-SQLite-003B57.svg)
![Playwright](https://img.shields.io/badge/browser%20tests-Playwright-2EAD33.svg)

A local-first crypto intelligence dashboard with live prices, interactive charts, portfolio tracking, alerts, AI-style market briefings, prediction experiments, backtesting, and a fake trading game.

This project began as a small Python command-line crypto tracker. It has since been upgraded into a Dockerized Flask web app designed to run privately on your own machine or local network.

![Local Crypto Cockpit dashboard preview](docs/dashboard-preview.svg)

## Why This Exists

Most crypto dashboards are either exchange-connected, cloud-first, or opaque about how their signals work. Local Crypto Cockpit takes the opposite path: it is a private, inspectable, educational dashboard for watching coins, testing simple models, tracking guesses, and understanding portfolio movement without handing over exchange credentials.

It is not a trading bot and it does not custody funds. It is a local product lab for market data, explainable signals, and personal performance experiments.

## What Makes It Different

| Differentiator | What it means |
| --- | --- |
| Local-first privacy | Runs on your machine with SQLite persistence and no exchange credentials. |
| Explainable experimentation | Predictions, briefings, alerts, and backtests are visible and testable instead of hidden behind a black box. |
| Portfolio-aware dashboard | Manual holdings, allocation, profit/loss, watchlists, and alerts live beside the chart. |
| Human vs model feedback loop | The app tracks user guesses and model guesses so performance can be compared over time. |
| Real validation story | Unit, integration, browser, lint, type-check, smoke, and Docker checks are part of the project workflow. |

## Highlights

- Dockerized local web app served from Flask.
- Browser dashboard available at `http://localhost:8000`.
- Searchable CoinGecko coin picker with canonical CoinGecko IDs.
- Configurable refresh interval and resilient price polling.
- SQLite persistence for prices, predictions, guesses, alerts, portfolio data, and game sessions.
- Animated canvas chart with ranges, zoom, scrubber, crosshair, overlays, comparison series, and responsive behavior.
- Portfolio cockpit with manual holdings, allocation, value, and profit/loss.
- Local watchlist for compact multi-coin tracking.
- Local alert rules for price thresholds, percent moves, and classifier direction flips.
- Deterministic AI-style market briefing generated from local data.
- Lightweight prediction tools, including a simple recurrent predictor, momentum classifier, and optional PyTorch LSTM training path.
- Human up/down guessing with accuracy tracking against model predictions.
- Historical backtesting panel for strategy experiments.
- Fake trading game with user trades, model opponent, cash, holdings, and profit/loss.
- CSV exports and Markdown performance reports.
- Browser-based Playwright tests with deterministic fixture data.
- Ruff, Mypy, unit, integration, browser, JavaScript, smoke, and Docker validation paths.

## Quick Start

The recommended way to run the app is Docker Compose:

```bash
docker compose up --build
```

Open the dashboard:

```text
http://localhost:8000
```

To access it from another device on the same local network, use your host machine's local IP address:

```text
http://<local-ip-address>:8000
```

Stop the app with:

```bash
docker compose down
```

Docker Compose mounts a named volume at `/app/data` so the SQLite database and saved model files survive container restarts.

## Try The Demo Flow

After starting the app:

1. Search for `bitcoin` or `ethereum`.
2. Change the chart range from Live to 1D or 7D.
3. Add a comparison coin.
4. Add a manual holding in the portfolio panel.
5. Create a price alert.
6. Open the market briefing card to read the local summary.
7. Run a backtest.
8. Start the trading game, place a fake buy or sell, then stop to reset.

This path shows the main product idea in a few minutes: private market tracking, explainable signals, portfolio context, and a lightweight experimentation loop.

## Local Development

Install Python dependencies:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
```

Run the Flask app directly:

```bash
python app.py
```

Run the smoke check:

```bash
python scripts/smoke_check.py
```

Run the full quality gate:

```bash
python scripts/quality_check.py
```

The quality gate validates Python tests, Python compilation, JavaScript syntax, Ruff, Mypy, and browser tests when Playwright is installed.

## Browser Tests

Browser tests use Playwright and a temporary SQLite database with deterministic fixture prices. They do not depend on live crypto prices or external APIs.

Install Chromium for Playwright:

```bash
python -m playwright install chromium
```

Run only the browser suite:

```bash
python -m unittest discover -s tests_browser
```

If Playwright is not installed, `python scripts/quality_check.py` reports the browser suite as skipped instead of silently ignoring it.

## Docker Validation

Build the image:

```bash
docker compose build
```

Run the smoke check inside Docker:

```bash
docker compose run --rm app python scripts/smoke_check.py
```

Run the app and check health:

```bash
docker compose up -d app
curl http://localhost:8000/health
docker compose down
```

Expected health response:

```json
{"ok": true, "status": "healthy"}
```

## Quality Signals

This repo is set up for a publishable engineering workflow:

- `scripts/quality_check.py` runs the main local quality gate.
- `.github/workflows/ci.yml` runs tests, browser validation, Docker build, and Docker smoke checks in GitHub Actions.
- `ruff.toml` and `mypy.ini` define linting and type-checking expectations.
- `tests/` covers backend services and endpoint behavior.
- `tests_browser/` verifies the real dashboard in Chromium through Playwright.
- `docs/architecture.md` explains the current architecture and data flow.
- `CONTRIBUTING.md` documents how to work on the project safely.
- `SECURITY.md` documents current security expectations and local-first scope.
- `CHANGELOG.md` tracks release-facing changes.
- `.github/dependabot.yml` keeps dependency maintenance visible after publishing.

## Configuration

Configuration is handled through environment variables. Docker Compose provides practical defaults.

| Variable | Default | Purpose |
| --- | --- | --- |
| `COINGECKO_BASE_URL` | `https://api.coingecko.com/api/v3` | CoinGecko API base URL. |
| `COINGECKO_TIMEOUT_SECONDS` | `10` | HTTP timeout for CoinGecko calls. |
| `CRYPTO_TRACKER_DB_PATH` | `data/crypto_tracker.db` | SQLite database path. |
| `CRYPTO_TRACKER_MODEL_DIR` | `data/models` | Saved model directory. |
| `PRICE_CACHE_TTL_SECONDS` | `10` | Current-price cache lifetime. |
| `PRICE_RETRY_ATTEMPTS` | `2` | Retry attempts for live price fetches. |
| `PRICE_RETRY_BACKOFF_SECONDS` | `0.25` | Delay between price retries. |
| `PRICE_POLL_THROTTLE_SECONDS` | `5` | Per-coin polling throttle. |
| `DEFAULT_REFRESH_SECONDS` | `15` | Default browser refresh interval. |
| `DEFAULT_STARTING_CASH` | `10000` | Trading game starting cash. |
| `DEFAULT_STARTING_COINS` | `0` | Trading game starting coin balance. |

No secrets are required for the current local CoinGecko integration. If future providers require keys, they should be configured through environment variables and never committed.

## Architecture

The app is intentionally small and local-first:

- `app.py` creates the Flask application and wires dependencies.
- `templates/` and `static/` provide the browser dashboard.
- `crypto_tracker/price_service.py` handles live CoinGecko prices, normalization, caching, retry, throttling, and stale fallbacks.
- `crypto_tracker/storage.py` owns SQLite schema initialization and persistence.
- `crypto_tracker/charting.py` builds chart payloads, overlays, comparison data, and summary metrics.
- `crypto_tracker/portfolio.py` validates holdings and computes allocation, value, and profit/loss.
- `crypto_tracker/briefing.py` creates deterministic plain-language market briefings from local data.
- `crypto_tracker/prediction.py` provides lightweight prediction and classifier outputs.
- `crypto_tracker/models/lstm.py` contains the optional trainable PyTorch LSTM path.
- `crypto_tracker/backtesting.py` replays strategies over stored history.
- `crypto_tracker/alerts.py`, `watchlist.py`, `accuracy.py`, `game.py`, `strategies.py`, and `exporting.py` support the rest of the cockpit features.

More detail is available in [docs/architecture.md](docs/architecture.md). The phase history and implementation ledger are kept in [AGENTS.md](AGENTS.md).

## API Overview

Core browser routes:

- `GET /`: Dashboard UI.
- `GET /health`: Runtime health check.

Data and workflow routes:

- `GET /api/coins?q=<query>`: Search cached CoinGecko coins.
- `GET /api/price?coin=<coin-id>`: Fetch and store the latest USD price.
- `GET /api/history?coin=<coin-id>&range=<live|1h|1d|7d|30d>`: Return stored chart history.
- `GET /api/chart?coin=<coin-id>&range=<live|1h|1d|7d|30d>&compare=<coin-id>`: Return richer chart data with overlays and comparison series.
- `GET /api/briefing?coin=<coin-id>&range=<live|1h|1d|7d|30d>`: Return a cached local market briefing.
- `GET /api/prediction?coin=<coin-id>`: Return lightweight model predictions.
- `POST /api/lstm/train`: Train and save a small per-coin PyTorch LSTM when PyTorch is installed.
- `GET /api/model-metrics?coin=<coin-id>&range=<live|1h|1d|7d|30d>`: Return stored model evaluation metrics.
- `POST /api/backtest`: Replay a selected strategy over stored historical prices.
- `POST /api/guess`: Store a user up/down guess.
- `GET /api/accuracy?coin=<coin-id>`: Return stored guess accuracy.
- `GET /api/portfolio`, `POST /api/portfolio/holdings`: View and update manual holdings.
- `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/<coin-id>`: Manage the persistent watchlist.
- `GET /api/watchlist/prices`: Fetch compact multi-coin watchlist price rows.
- `GET /api/alerts`, `POST /api/alerts`, `DELETE /api/alerts/<rule-id>`, `POST /api/alerts/events/clear`: Manage alert rules and events.
- `GET /api/export/<prices|guesses|predictions|game_sessions>`: Download CSV exports.
- `GET /api/report?coin=<coin-id>`: Download a Markdown performance report.
- `GET /api/game`, `POST /api/game/start`, `POST /api/game/stop`, `POST /api/game/buy`, `POST /api/game/sell`: Trading game endpoints.

## Repository Map

```text
.
+-- app.py
+-- crypto_tracker/
|   +-- alerts.py
|   +-- backtesting.py
|   +-- briefing.py
|   +-- charting.py
|   +-- portfolio.py
|   +-- price_service.py
|   +-- storage.py
|   +-- models/lstm.py
+-- static/
+-- templates/
+-- tests/
+-- tests_browser/
+-- scripts/
+-- docs/
+-- Dockerfile
+-- docker-compose.yml
+-- requirements.txt
+-- requirements-dev.txt
+-- production_upgrade_plan.md
```

The original legacy scripts are still present:

- `crypto_data_collector.py`: original command-line tracker.
- `crypto_price_visualizer.py`: original Matplotlib visualizer.
- `stockPrediction.ipynb`: original experimental prediction notebook.

## Project Status

The original tracker upgrade roadmap is complete through its first major release path, including Docker, the web UI, price data, charts, predictions, guessing, game mode, settings, persistence, alerts, exports, profiles, portfolio cockpit, browser tests, and quality tooling.

The active production roadmap lives in [production_upgrade_plan.md](production_upgrade_plan.md). Completed production phases include:

- App factory and dependency injection.
- Endpoint integration test suite.
- Premium portfolio cockpit.
- Animated interactive charts.
- AI market briefing.
- Browser-based UI validation infrastructure.

Release-facing changes are tracked in [CHANGELOG.md](CHANGELOG.md).

## Contributing And Security

Contributions are welcome through focused issues and pull requests. Start with [CONTRIBUTING.md](CONTRIBUTING.md) for setup, validation, and pull request expectations.

For security guidance, see [SECURITY.md](SECURITY.md). The short version: do not commit secrets or local databases, and treat the current app as a trusted local-network tool unless future hosted-mode hardening is completed.

## License

This project is released under the [MIT License](LICENSE).

## GitHub Publishing Notes

Recommended repository name:

```text
local-crypto-cockpit
```

Recommended GitHub description:

```text
Local-first Docker crypto dashboard with live prices, portfolio tracking, interactive charts, alerts, AI-style briefings, predictions, backtesting, and a trading game.
```

Suggested topics:

```text
crypto, flask, docker, sqlite, dashboard, portfolio, charts, playwright, machine-learning, local-first
```

## Disclaimer

This project is for local educational use. Price predictions, classifier output, market briefings, backtests, and trading-game behavior are not financial advice.
