# Production Upgrade Plan

## Product Vision

Turn Crypto Tracker into a premium local-first crypto intelligence cockpit: a fast, visually polished dashboard that blends portfolio awareness, explainable signals, risk context, alerts, backtesting, and personal performance storytelling without requiring users to hand over exchange credentials.

## Target User

- Crypto-curious builders who want a private local dashboard.
- Active retail traders who want lightweight signals and experiments, not custody.
- Portfolio hobbyists who want readable stories about what changed and why.
- Developers evaluating a portfolio-worthy AI/data product.

## Design Direction

The app should feel like a focused trading cockpit, not a marketing page. Use dense but calm information layout, high-quality animated charts, clear state labels, compact controls, and mobile-first panels. Visual polish should come from chart interaction, typography, spacing, and data storytelling rather than decorative backgrounds.

## Unique Differentiators

- Local-first privacy with optional cloud sync later.
- Explainable AI signals, not black-box predictions.
- Human-vs-model performance tracking.
- Scenario simulator and backtest lab inside the same product.
- Risk and volatility language written for normal humans.
- Portfolio storytelling that turns raw price movement into a daily briefing.

## Whole-Project Review

- Architecture: The single Flask service is appropriate for the current local app. Next production step is modular app factory wiring and clearer service boundaries for deployability.
- Backend: Core endpoints are readable and tested. The next gains are endpoint-level tests, app factory dependency injection, and structured logs.
- Frontend: Vanilla JS is still manageable, but the dashboard needs stronger visual hierarchy, charting sophistication, and fewer long global functions.
- Database: SQLite migrations are additive and safe. Future work should introduce explicit migration tests and richer portfolio holdings tables.
- Performance: TTL caching, retry, and throttling exist. Watchlist polling should eventually batch or schedule requests more intelligently.
- Reliability: Stale states are visible. The app still needs richer health diagnostics, background task visibility, and observability.
- UX/UI Polish: Tabs help, but the app needs a premium chart cockpit, onboarding, empty-state design, and mobile tuning.
- Charts/Data Visualization: Canvas chart is functional. Production should use advanced interactions, overlays, annotations, and comparison views.
- AI/Model Features: LSTM and classifier are credible baselines. Next step is explainability, confidence calibration, drift tracking, and scenario tests.
- Security: Local profiles are not auth. Production needs real auth only when cloud features arrive, plus CSRF/session hardening for web deployment.
- Testing: Unit coverage is good. Add API integration tests, browser smoke tests, migration tests, and visual checks.
- Deployment: Docker Compose works conceptually. Production needs environment separation, image scanning, and cloud deployment documentation.
- Documentation: README, AGENTS, and architecture docs are useful. Add screenshots, demo flow, and operational runbooks.
- Monetization Potential: Strong if positioned as a private AI crypto cockpit with premium signals, reports, and sync.
- Competitive Differentiation: The promising angle is local-first explainable intelligence plus personal performance storytelling.

## Phase 1: App Factory And Dependency Injection

- Objective: Make the backend easier to test, configure, and deploy.
- User-facing outcome: More reliable startup and cleaner environments.
- Backend work: Convert global Flask setup into `create_app(config)`; inject store, services, model path, and game state.
- Frontend work: None beyond preserving current endpoints.
- Database changes: None.
- Testing requirements: Add Flask test-client fixtures with temporary SQLite DBs.
- Acceptance criteria: API tests can run without touching `data/crypto_tracker.db`.

## Phase 2: Endpoint Integration Test Suite

- Objective: Cover success and failure cases for public API routes.
- User-facing outcome: Fewer regressions in real workflows.
- Backend work: Add tests for profiles, exports, alerts, watchlist, prediction, backtest, and game endpoints.
- Frontend work: None.
- Database changes: None.
- Testing requirements: Fixture-backed test client and fake price services.
- Acceptance criteria: Every route has at least one success and one meaningful failure test.

## Phase 3: Premium Portfolio Cockpit

- Objective: Add a portfolio-first home view.
- User-facing outcome: Users can see holdings, allocation, value, and P/L at a glance.
- Backend work: Add holdings and transactions services.
- Frontend work: Build compact allocation, P/L, watchlist, and alert panels.
- Database changes: Add `holdings` and `portfolio_transactions` tables.
- Testing requirements: Holdings math, transaction validation, portfolio summary tests.
- Acceptance criteria: A user can manually enter holdings and see current portfolio value.

## Phase 4: Animated Interactive Charts

- Objective: Make charts feel production-grade.
- User-facing outcome: Smooth inspectable charts with overlays and comparison modes.
- Backend work: Add richer chart data endpoint with min/max, volume placeholder, and event overlays.
- Frontend work: Add zoom, crosshair, range scrubber, annotations, and comparison lines.
- Database changes: Optional chart annotation table.
- Testing requirements: Chart endpoint fixtures and browser layout checks.
- Acceptance criteria: Desktop and mobile charts are readable, responsive, and interactive.

## Phase 5: AI Market Briefing

- Objective: Summarize market context in plain language.
- User-facing outcome: A concise briefing explains what moved, what signals say, and what risk changed.
- Backend work: Build deterministic briefing generator first; later plug in an LLM provider behind env configuration.
- Frontend work: Add briefing card with sections for price, trend, risk, alerts, and model confidence.
- Database changes: Add `briefings` cache table.
- Testing requirements: Snapshot tests for briefing text from fixture data.
- Acceptance criteria: Briefing works offline from local data and never blocks price polling.

## Phase 6: Signal Explanations

- Objective: Make predictions understandable.
- User-facing outcome: Each up/down signal explains the inputs that influenced it.
- Backend work: Add explanation metadata to classifier and LSTM fallback outputs.
- Frontend work: Show signal factors, confidence, and caveats beside predictions.
- Database changes: Add explanation JSON column to predictions or a linked table.
- Testing requirements: Explanation shape and fallback tests.
- Acceptance criteria: Every ready prediction has a user-readable explanation.

## Phase 7: Risk And Volatility Scoring

- Objective: Add practical risk context.
- User-facing outcome: Users see volatility, drawdown, trend stability, and risk labels.
- Backend work: Add risk scoring module from stored history.
- Frontend work: Add risk meter and compact risk factor list.
- Database changes: Optional cached `risk_snapshots` table.
- Testing requirements: Fixture tests for low/high volatility and drawdown.
- Acceptance criteria: Risk score updates with chart range and handles sparse data.

## Phase 8: Whale, News, And Event Overlays

- Objective: Add external context overlays without overwhelming the local app.
- User-facing outcome: Charts show relevant events and possible catalysts.
- Backend work: Add pluggable event providers with API-key env vars and safe disabled defaults.
- Frontend work: Add overlay toggles and event markers.
- Database changes: Add `market_events` table.
- Testing requirements: Provider normalization and disabled-provider tests.
- Acceptance criteria: App works with no keys and enriches charts when providers are configured.

## Phase 9: Scenario Simulator

- Objective: Let users model “what if” moves.
- User-facing outcome: Users can simulate price changes and portfolio impact.
- Backend work: Add scenario calculator using holdings and current prices.
- Frontend work: Add sliders for price move, allocation change, and time horizon.
- Database changes: Optional saved `scenarios` table.
- Testing requirements: Scenario math tests.
- Acceptance criteria: Simulator updates instantly and can save/load scenarios.

## Phase 10: Prediction Confidence Tracking

- Objective: Calibrate model trust over time.
- User-facing outcome: Users can see when the model is overconfident or improving.
- Backend work: Add calibration bins and rolling model performance summaries.
- Frontend work: Add confidence-vs-accuracy chart.
- Database changes: Add materialized model metric snapshots if needed.
- Testing requirements: Calibration fixture tests.
- Acceptance criteria: Confidence chart updates from stored predictions.

## Phase 11: Portfolio Storytelling

- Objective: Convert portfolio history into digestible narratives.
- User-facing outcome: Daily/weekly stories explain winners, losers, risk, and behavior.
- Backend work: Add report generator for portfolio timeline.
- Frontend work: Add timeline view and downloadable report.
- Database changes: Add report cache metadata.
- Testing requirements: Report generation tests from fixture portfolios.
- Acceptance criteria: A weekly report can be generated locally without external services.

## Phase 12: Onboarding Flow

- Objective: Make first launch feel intentional.
- User-facing outcome: New users create a profile, choose coins, and optionally add holdings quickly.
- Backend work: Add onboarding completion setting.
- Frontend work: Add first-run modal or full-screen flow.
- Database changes: Store onboarding state in `profile_settings`.
- Testing requirements: Static asset and settings tests.
- Acceptance criteria: Empty databases guide users into a useful dashboard in under two minutes.

## Phase 13: Mobile-First Refinement

- Objective: Make the app excellent on phones and tablets.
- User-facing outcome: Key tracking, alerts, and portfolio views work comfortably on mobile.
- Backend work: None.
- Frontend work: Rework responsive grids, touch targets, chart height, sticky controls, and tab overflow.
- Database changes: None.
- Testing requirements: Browser screenshots at mobile/tablet/desktop widths.
- Acceptance criteria: No text overflow or incoherent overlapping at target viewports.

## Phase 14: Production Authentication

- Objective: Prepare for cloud deployment while preserving local mode.
- User-facing outcome: Users can create secure accounts if they opt into hosted sync.
- Backend work: Add auth service, sessions, CSRF protection, and password reset flow.
- Frontend work: Add sign-in/sign-up/account screens.
- Database changes: Add users, sessions, and profile ownership tables.
- Testing requirements: Auth, authorization, and CSRF tests.
- Acceptance criteria: Local mode remains password-free; cloud mode requires secure auth.

## Phase 15: Cloud Deployment Path

- Objective: Add a deployable hosted architecture.
- User-facing outcome: Optional hosted version with persistent accounts and backups.
- Backend work: Add production config, Gunicorn, managed DB option, and secrets documentation.
- Frontend work: Add environment-aware branding and status page link.
- Database changes: Add migration path from SQLite to Postgres if needed.
- Testing requirements: Docker build, health checks, deployment smoke tests.
- Acceptance criteria: Fresh cloud deployment can pass health and smoke checks.

## Phase 16: Observability And Operations

- Objective: Make failures diagnosable.
- User-facing outcome: More reliable service and clearer issue handling.
- Backend work: Add structured logs, request IDs, metrics, error tracking hooks, and diagnostics endpoint.
- Frontend work: Add support/debug panel for local diagnostics.
- Database changes: Optional local `system_events` table.
- Testing requirements: Logging and health endpoint tests.
- Acceptance criteria: API failures include traceable request IDs and operational status.

## Phase 17: Security Hardening

- Objective: Reduce web and supply-chain risk.
- User-facing outcome: Safer local and hosted app.
- Backend work: Add security headers, CSRF for mutating routes in hosted mode, input audit, dependency scanning.
- Frontend work: Avoid unsafe HTML injection and tighten link/download handling.
- Database changes: None.
- Testing requirements: Security header tests and dependency audit in CI.
- Acceptance criteria: Baseline web security checklist passes.

## Phase 18: Subscription Readiness

- Objective: Prepare monetization without adding payment complexity too early.
- User-facing outcome: Clear free/premium boundaries for future hosted edition.
- Backend work: Add feature flag and entitlement interfaces.
- Frontend work: Add non-blocking premium badges and upgrade placeholders.
- Database changes: Add entitlements table for cloud mode.
- Testing requirements: Feature flag tests.
- Acceptance criteria: Premium features can be toggled without code changes.

## Phase 19: Payment Integration

- Objective: Enable real subscriptions for hosted premium features.
- User-facing outcome: Users can upgrade for cloud sync, AI briefings, and advanced data overlays.
- Backend work: Add Stripe checkout/customer portal webhooks.
- Frontend work: Add billing screen and upgrade flow.
- Database changes: Add billing customer/subscription tables.
- Testing requirements: Webhook fixture tests and entitlement sync tests.
- Acceptance criteria: Subscription state reliably controls premium feature access.

## Phase 20: Launch Readiness

- Objective: Package the app for a credible public release.
- User-facing outcome: Product feels finished, trustworthy, and easy to try.
- Backend work: Freeze API surface, add migration runbook, finalize backup/restore flow.
- Frontend work: Add screenshots, demo data mode, refined empty states, and polished copy.
- Database changes: Final migration audit.
- Testing requirements: Full CI, Docker build, browser smoke, visual QA, fresh-install test.
- Acceptance criteria: README, demo, deployment, monitoring, and support paths are complete.

## Launch-Readiness Checklist

- Full unit, API, browser, and Docker checks pass.
- Fresh clone starts with one documented command.
- Empty database onboarding works.
- Stale data, API failure, and model-unavailable states are clear.
- No secrets are committed.
- Security headers and dependency audit are in CI.
- Screenshots and demo data are present.
- Pricing and positioning are clear for the intended audience.
