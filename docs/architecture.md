# Crypto Tracker Architecture

## Runtime Shape

Crypto Tracker is a single-container local Flask application. Flask serves the HTML shell, static JavaScript/CSS, and JSON/CSV/Markdown endpoints. The browser polls the backend for market data and app state. SQLite stores durable local data under the Docker `/app/data` volume.

## Backend Modules

- `app.py`: Flask `create_app(config, dependencies)` factory, route registration, dependency wiring, profile-aware request handling, and game/session orchestration.
- `crypto_tracker/charting.py`: Chart payload formatting, min/max/change summaries, volume placeholders, overlays, and comparison-series normalization.
- `crypto_tracker/briefing.py`: Deterministic local market briefing generation from stored prices, alerts, and prediction metrics.
- `crypto_tracker/price_service.py`: CoinGecko simple-price access, input validation, TTL caching, retry/backoff, per-coin throttling, stale fallback metadata, and recent in-memory history.
- `crypto_tracker/market_history.py`: CoinGecko market-chart backfill and range helpers.
- `crypto_tracker/coin_directory.py`: CoinGecko coin-list sync and cached local search.
- `crypto_tracker/storage.py`: SQLite schema migrations and persistence methods.
- `crypto_tracker/models/lstm.py`: Small PyTorch LSTM training, save/load, and fallback prediction bridge.
- `crypto_tracker/prediction.py`: Lightweight baseline prediction and momentum classifier.
- `crypto_tracker/portfolio.py`: Manual holding validation and portfolio value/allocation/profit-loss summary math.
- `crypto_tracker/backtesting.py`: Historical replay engine for strategy performance.
- `crypto_tracker/strategies.py`: Shared model-opponent/backtest strategy decisions.
- `crypto_tracker/alerts.py`: Alert rule validation and trigger evaluation.
- `crypto_tracker/exporting.py`: CSV export and Markdown report formatting.
- `crypto_tracker/game.py`: In-memory active trading-game state.

## Data Flow

1. The browser requests `/api/price` for the selected CoinGecko ID.
2. `PriceService` normalizes and stores the latest price, or returns cached/stale data when CoinGecko is unavailable.
3. Pending guesses, predictions, and alerts are resolved against the new price.
4. `/api/history` returns stored data for the selected chart range, backfilling from CoinGecko when needed.
5. `/api/chart` returns richer chart data with summaries, placeholder volume metadata, alert/prediction overlays, and optional comparison series.
6. `/api/briefing` reads only local SQLite data and returns a cached plain-language briefing for the selected coin/range.
7. Portfolio, prediction, backtesting, watchlist, alert, export, and report endpoints read from SQLite and return local derived data.

## SQLite Data

SQLite stores coins, price points, predictions, guesses, game sessions, portfolio holdings, portfolio transactions, watchlist selections, alert rules, alert events, local profiles, profile settings, and cached briefings. Migrations are additive and idempotent through `PRAGMA user_version`; existing data is preserved and old profile-scoped rows default to the `Local User` profile.

## Frontend

The frontend is vanilla JavaScript. It uses top-level tabs for Track, Predict, Backtest, Guess, and Game. The Track chart uses canvas rendering with range controls, zoom, a scrubber, crosshair inspection, annotation markers, and comparison lines. The market briefing card fetches separately from price polling so local narrative generation does not block refreshes. It keeps selected profile state in browser `localStorage`, sends `profile_id` with profile-scoped requests, and degrades price data to cached/stale UI states when external APIs fail.

## Deployment

Docker Compose builds the app image, exposes port `8000`, and mounts `crypto_tracker_data` at `/app/data`. Environment variables configure CoinGecko URL/timeouts, price cache TTL, retry attempts, retry backoff, polling throttle, model directory, refresh interval, and game defaults.

## Quality Gates

Use `python scripts/quality_check.py` or `make quality` to run unit tests, Python compilation, JavaScript syntax validation, and Ruff checks when installed. GitHub Actions runs the same quality script and a Docker Compose build on pushes and pull requests.

## App Factory

The backend exposes `create_app(config=None, dependencies=None)` so tests and deployments can construct isolated Flask app instances. Production startup still uses `python app.py`, which calls the factory and serves on port `8000`. Tests can pass a temporary `DATABASE_PATH` and avoid touching `data/crypto_tracker.db`.
