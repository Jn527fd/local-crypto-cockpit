# Changelog

All notable changes to Local Crypto Cockpit are documented here.

This project uses a simple date-based changelog while it is moving toward a first public release.

## Unreleased

- Continued production upgrade roadmap work from `production_upgrade_plan.md`.
- Browser-based UI validation added with Playwright.
- AI-style market briefing added from deterministic local data.

## Initial Public Release Candidate

- Dockerized Flask web dashboard.
- Live CoinGecko price tracking with cache, retry, throttling, and stale fallback behavior.
- SQLite persistence for prices, predictions, guesses, alerts, watchlists, profiles, portfolio data, and completed game sessions.
- Animated canvas charts with range controls, zoom, scrubber, crosshair, comparison series, and overlays.
- Portfolio cockpit with manual holdings, allocation, current value, and profit/loss.
- Watchlist and alert management.
- Lightweight prediction, classifier, optional PyTorch LSTM training, and model metrics.
- Human up/down guessing and model accuracy comparison.
- Historical strategy backtesting.
- Fake trading game with a model opponent.
- CSV exports and Markdown reports.
- Unit, integration, browser, lint, type-check, smoke, Docker, and CI validation paths.
