# Upgrade Roadmap

This roadmap suggests the next 15 phases to turn the current local crypto tracker into a more impressive, polished, and technically credible application. Each phase is intended to be independently useful, testable, and small enough to avoid destabilizing the project.

## Phase 1: Persistent Local Storage

### What To Build

Add SQLite persistence for price history, predictions, user guesses, classifier outcomes, and completed game sessions.

### How To Implement

- Add a small `storage.py` module using Python's built-in `sqlite3`.
- Create tables for prices, predictions, guesses, accuracy outcomes, and game sessions.
- Keep in-memory caches for fast UI updates, but write important events to SQLite.
- Store the database in a Docker volume, such as `/app/data/crypto_tracker.db`.

### How To Test

- Add unit tests for table creation.
- Add tests for saving and reading price points.
- Add tests for guess and prediction persistence.
- Add a Docker Compose volume smoke test.

### What This Adds

The app stops forgetting everything on restart and becomes a real local tracking system instead of a temporary dashboard.

## Phase 2: Searchable Coin Directory

### What To Build

Replace the curated coin dropdown with a searchable CoinGecko coin directory.

### How To Implement

- Fetch `/coins/list` from CoinGecko.
- Cache the coin list locally in memory and optionally SQLite.
- Add a backend endpoint like `/api/coins?q=bitcoin`.
- Add a searchable input in the UI with result suggestions.
- Store and use CoinGecko IDs internally, not display names.

### How To Test

- Unit test coin filtering and normalization.
- Test fallback behavior when CoinGecko coin-list fetch fails.
- Browser-test selecting coins with duplicate symbols or similar names.

### What This Adds

The app moves from a demo tracker to a broad crypto explorer that can track thousands of coins.

## Phase 3: Historical Backfill

### What To Build

When a user selects a coin, fetch recent historical price data so charts and models have useful context immediately.

### How To Implement

- Add a `market_history.py` service around CoinGecko's market chart endpoint.
- Fetch 1-day, 7-day, and 30-day history depending on the selected chart range.
- Insert fetched points into local storage.
- Deduplicate points by coin and timestamp.
- Keep live polling layered on top of backfilled history.

### How To Test

- Unit test CoinGecko response normalization.
- Test duplicate timestamp handling.
- Test behavior when historical fetch partially fails.
- Verify charts render useful data immediately after coin selection.

### What This Adds

Charts and predictions become useful right away instead of waiting for live points to accumulate.

## Phase 4: Multi-Range Interactive Charts

### What To Build

Upgrade the chart into an interactive price explorer with selectable ranges.

### How To Implement

- Add chart range controls: live, 1 hour, 1 day, 7 days, 30 days.
- Add hover tooltips showing timestamp and price.
- Add min, max, and current price markers.
- Keep the implementation dependency-light with canvas, or introduce a focused chart library if needed.

### How To Test

- Unit test chart-data endpoint ordering and range filtering.
- Add browser checks for empty, short, and long datasets.
- Verify mobile chart layout does not overflow.

### What This Adds

The app feels like a real market dashboard instead of a simple live ticker.

## Phase 5: Model Evaluation Dashboard

### What To Build

Show model performance over time with accuracy, prediction error, confidence, and trend charts.

### How To Implement

- Store each model prediction with timestamp, price, confidence, and later outcome.
- Add backend summary endpoints for model accuracy and mean absolute error.
- Add UI panels for classifier accuracy, LSTM error, and recent prediction history.
- Add filters by coin and time range.

### How To Test

- Unit test outcome resolution.
- Unit test accuracy and error calculations.
- Add fixed fixture data to verify dashboard summaries.

### What This Adds

The project becomes honest about model performance and can compare prediction quality over time.

## Phase 6: Real PyTorch LSTM Training Pipeline

### What To Build

Replace the lightweight baseline predictor with a real, small PyTorch LSTM pipeline.

### How To Implement

- Move notebook logic into `crypto_tracker/models/lstm.py`.
- Train on locally stored historical prices.
- Save model weights per coin or use one generic model for early versions.
- Add a training endpoint or CLI command, not automatic training on every request.
- Keep a fallback model when trained weights are unavailable.

### How To Test

- Unit test dataset preparation and tensor shapes.
- Add a tiny fixture dataset for fast training smoke tests.
- Test model save/load behavior.
- Verify prediction endpoint falls back gracefully if no trained model exists.

### What This Adds

The old notebook becomes a real application feature, and the ML story becomes much more credible.

## Phase 7: Backtesting Engine

### What To Build

Add a backtesting tool that replays historical prices and evaluates model and strategy performance.

### How To Implement

- Add a backtest module that steps through historical price points.
- Simulate classifier predictions, user-like strategies, and trading strategy outcomes.
- Report win rate, profit/loss, drawdown, and number of trades.
- Add a UI page or panel for running simple backtests.

### How To Test

- Unit test deterministic backtests with fixture price data.
- Test buy/sell accounting and edge cases.
- Verify no future price leaks into past predictions.

### What This Adds

The app becomes an experimentation lab rather than only a live tracker.

## Phase 8: Strategy Builder

### What To Build

Let users choose simple model-opponent strategies without editing code.

### How To Implement

- Add predefined strategies: momentum, mean reversion, classifier only, hold, random baseline.
- Store strategy settings in the game session.
- Add UI controls for model opponent behavior.
- Keep strategies as small classes or functions with a shared interface.

### How To Test

- Unit test each strategy's decision output.
- Test strategy switching before game start.
- Test that strategy settings are recorded with completed games.

### What This Adds

The trading game becomes configurable and educational instead of hardcoded.

## Phase 9: Portfolio Watchlist

### What To Build

Allow users to track several coins at once in a compact watchlist.

### How To Implement

- Add a watchlist table with coin, price, 24h change, prediction, and alert status.
- Poll selected watchlist coins at a safe interval.
- Store watchlist selections in SQLite.
- Keep the detailed chart focused on one selected coin.

### How To Test

- Unit test watchlist storage.
- Test multiple coin price response formatting.
- Browser-test adding, removing, and selecting watchlist coins.

### What This Adds

The app becomes a personal crypto dashboard, not only a single-coin tool.

## Phase 10: Alerts And Notifications

### What To Build

Add local alerts for price thresholds, percent moves, and model direction changes.

### How To Implement

- Add alert rules: above price, below price, percent change, classifier flips direction.
- Evaluate alerts during polling.
- Display triggered alerts in the UI.
- Optionally add browser notifications with user permission.

### How To Test

- Unit test alert trigger conditions.
- Test alert deduplication.
- Browser-test alert display and clearing.

### What This Adds

The app becomes proactive and useful while running in the background.

## Phase 11: API Rate Limit Protection

### What To Build

Make external API usage safer and more resilient.

### How To Implement

- Add request caching with TTLs.
- Add retry-with-backoff for transient failures.
- Add per-coin polling throttles.
- Show stale-data warnings in the UI when external APIs fail.
- Add environment settings for request timeouts and cache TTLs.

### How To Test

- Unit test cache hits and misses.
- Test retry behavior with fake failing fetchers.
- Test stale-data UI response from backend status fields.

### What This Adds

The project becomes reliable enough to leave running without constantly breaking on API hiccups.

## Phase 12: Better Frontend Experience

### What To Build

Polish the UI into a richer, more professional dashboard.

### How To Implement

- Add tabbed sections for Track, Predict, Guess, Game, and Backtest.
- Improve loading, empty, and error states.
- Add responsive layout refinements for phones and tablets.
- Add accessible labels and keyboard-friendly controls.
- Add light/dark mode only if it stays clean and readable.

### How To Test

- Browser-test desktop and mobile widths.
- Verify text does not overflow controls.
- Manually test keyboard navigation.
- Run JavaScript syntax checks after every UI change.

### What This Adds

The app starts to feel like a finished product rather than a collection of features.

## Phase 13: Export And Reporting

### What To Build

Let users export useful project data.

### How To Implement

- Add CSV exports for price history, guesses, predictions, and game sessions.
- Add a simple markdown or HTML report summarizing model and user performance.
- Add download buttons in the UI.
- Keep exports generated locally from SQLite.

### How To Test

- Unit test CSV formatting.
- Test report generation with fixture data.
- Verify browser downloads return correct content type and filename.

### What This Adds

The app can produce shareable artifacts and evidence of performance over time.

## Phase 14: Authentication-Free Local Profiles

### What To Build

Add local profiles so multiple people can compare guesses and game results on the same machine.

### How To Implement

- Add a `profiles` table in SQLite.
- Let users create/select a local display name.
- Associate guesses, game sessions, and settings with a profile.
- Do not add passwords or remote accounts.

### How To Test

- Unit test profile creation and selection.
- Test that guesses and game sessions are isolated by profile.
- Browser-test switching profiles without losing app state.

### What This Adds

The app becomes more social and replayable while staying private and local.

## Phase 15: Release-Ready Project Quality

### What To Build

Bring the repo up to a standard where it feels polished, maintainable, and easy for others to run.

### How To Implement

- Add a `Makefile` or `justfile` for common commands.
- Add formatting and linting with `ruff`.
- Add type checks with `mypy` or `pyright` if the codebase stays type-friendly.
- Add GitHub Actions or a local CI script for tests, linting, and Docker build.
- Add screenshots or a short demo GIF to the README.
- Add architecture notes for backend modules and data flow.

### How To Test

- Run full test suite.
- Run lint and formatting checks.
- Build Docker image from scratch.
- Run a manual browser smoke test.
- Verify README commands work on a fresh checkout.

### What This Adds

The project becomes portfolio-ready: easy to understand, easy to run, and credible as a polished engineering artifact.
