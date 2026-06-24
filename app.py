from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any, Mapping

from flask import Blueprint, Flask, Response, current_app, jsonify, render_template, request

from crypto_tracker.accuracy import AccuracyTracker, AccuracyTrackerError
from crypto_tracker.alerts import (
    AlertError,
    alert_type_options,
    evaluate_alert_rules,
    normalize_alert_type,
    validate_alert_threshold,
)
from crypto_tracker.backtesting import BacktestError, run_backtest
from crypto_tracker.briefing import build_market_briefing
from crypto_tracker.charting import alert_event_overlays, build_chart_payload, parse_comparison_coins, prediction_overlays
from crypto_tracker.coin_directory import CoinDirectory
from crypto_tracker.exporting import ExportError, build_markdown_report, normalize_export_dataset, rows_to_csv
from crypto_tracker.game import GameError, TradingGame
from crypto_tracker.market_history import MarketHistoryService, since_for_range
from crypto_tracker.models.lstm import predict_trained_lstm_or_fallback, train_lstm_model
from crypto_tracker.prediction import classify_direction
from crypto_tracker.portfolio import PortfolioError, build_portfolio_summary, normalize_holding_input
from crypto_tracker.price_service import PriceHistoryCache, PriceService, PriceServiceError, normalize_coin_id
from crypto_tracker.storage import CryptoTrackerStore
from crypto_tracker.strategies import StrategyError, decide_direction, normalize_strategy, strategy_options
from crypto_tracker.watchlist import format_watchlist_price


DEFAULT_COINS = [
    {"id": "bitcoin", "name": "Bitcoin", "symbol": "BTC"},
    {"id": "ethereum", "name": "Ethereum", "symbol": "ETH"},
    {"id": "solana", "name": "Solana", "symbol": "SOL"},
    {"id": "cardano", "name": "Cardano", "symbol": "ADA"},
    {"id": "dogecoin", "name": "Dogecoin", "symbol": "DOGE"},
    {"id": "litecoin", "name": "Litecoin", "symbol": "LTC"},
    {"id": "ripple", "name": "XRP", "symbol": "XRP"},
    {"id": "polkadot", "name": "Polkadot", "symbol": "DOT"},
]

bp = Blueprint("crypto_tracker", __name__)


@dataclass
class CryptoTrackerDependencies:
    store: CryptoTrackerStore
    coin_directory: CoinDirectory
    market_history: MarketHistoryService
    price_cache: PriceHistoryCache
    price_service: PriceService
    accuracy_tracker: AccuracyTracker
    trading_game: TradingGame
    model_dir: str
    default_coins: list[dict[str, str]]
    active_game_session_id: int | None = None


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def default_config() -> dict[str, Any]:
    return {
        "COINGECKO_BASE_URL": os.getenv("COINGECKO_BASE_URL", "https://api.coingecko.com/api/v3").rstrip("/"),
        "DATABASE_PATH": os.getenv("CRYPTO_TRACKER_DB_PATH", "data/crypto_tracker.db"),
        "MODEL_DIR": os.getenv("CRYPTO_TRACKER_MODEL_DIR", "data/models"),
        "DEFAULT_REFRESH_SECONDS": _env_int("DEFAULT_REFRESH_SECONDS", 15),
        "DEFAULT_STARTING_CASH": os.getenv("DEFAULT_STARTING_CASH", "10000"),
        "DEFAULT_STARTING_COINS": os.getenv("DEFAULT_STARTING_COINS", "0"),
        "COINGECKO_TIMEOUT_SECONDS": _env_int("COINGECKO_TIMEOUT_SECONDS", 10),
        "PRICE_CACHE_TTL_SECONDS": _env_int("PRICE_CACHE_TTL_SECONDS", 10),
        "PRICE_RETRY_ATTEMPTS": _env_int("PRICE_RETRY_ATTEMPTS", 2),
        "PRICE_RETRY_BACKOFF_SECONDS": _env_float("PRICE_RETRY_BACKOFF_SECONDS", 0.25),
        "PRICE_POLL_THROTTLE_SECONDS": _env_int("PRICE_POLL_THROTTLE_SECONDS", 5),
        "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
        "DEFAULT_COINS": [dict(coin) for coin in DEFAULT_COINS],
    }


def build_dependencies(config: Mapping[str, Any]) -> CryptoTrackerDependencies:
    default_coins = [dict(coin) for coin in config.get("DEFAULT_COINS", DEFAULT_COINS)]
    store = CryptoTrackerStore(config["DATABASE_PATH"])
    store.upsert_coins(default_coins, source="seed")

    base_url = str(config["COINGECKO_BASE_URL"]).rstrip("/")
    timeout_seconds = int(config["COINGECKO_TIMEOUT_SECONDS"])
    price_cache = PriceHistoryCache(max_points=240)
    price_service = PriceService(
        base_url=base_url,
        cache=price_cache,
        store=store,
        timeout_seconds=timeout_seconds,
        cache_ttl_seconds=int(config["PRICE_CACHE_TTL_SECONDS"]),
        retry_attempts=int(config["PRICE_RETRY_ATTEMPTS"]),
        retry_backoff_seconds=float(config["PRICE_RETRY_BACKOFF_SECONDS"]),
        throttle_seconds=int(config["PRICE_POLL_THROTTLE_SECONDS"]),
    )
    return CryptoTrackerDependencies(
        store=store,
        coin_directory=CoinDirectory(base_url=base_url, store=store, timeout_seconds=timeout_seconds),
        market_history=MarketHistoryService(base_url=base_url, store=store, timeout_seconds=timeout_seconds),
        price_cache=price_cache,
        price_service=price_service,
        accuracy_tracker=AccuracyTracker(max_records=500),
        trading_game=TradingGame(),
        model_dir=str(config["MODEL_DIR"]),
        default_coins=default_coins,
    )


def create_app(
    config: Mapping[str, Any] | None = None,
    dependencies: CryptoTrackerDependencies | None = None,
) -> Flask:
    settings = default_config()
    if config:
        settings.update(config)
    settings["COINGECKO_BASE_URL"] = str(settings["COINGECKO_BASE_URL"]).rstrip("/")

    logging.basicConfig(level=str(settings["LOG_LEVEL"]))
    flask_app = Flask(__name__)
    flask_app.config.update(settings)
    flask_app.config["CRYPTO_TRACKER_DEPENDENCIES"] = dependencies or build_dependencies(settings)
    flask_app.register_blueprint(bp)
    return flask_app


def get_dependencies() -> CryptoTrackerDependencies:
    return current_app.config["CRYPTO_TRACKER_DEPENDENCIES"]


@bp.get("/")
def index() -> str:
    dependencies = get_dependencies()
    default_coin = dependencies.default_coins[0] if dependencies.default_coins else DEFAULT_COINS[0]
    return render_template(
        "index.html",
        default_coin=default_coin,
        default_coins=dependencies.default_coins or DEFAULT_COINS,
        default_refresh_seconds=current_app.config["DEFAULT_REFRESH_SECONDS"],
        default_starting_cash=current_app.config["DEFAULT_STARTING_CASH"],
        default_starting_coins=current_app.config["DEFAULT_STARTING_COINS"],
    )


@bp.get("/health")
def health():
    return jsonify({"ok": True, "status": "healthy"})


@bp.get("/api/coins")
def api_coins():
    dependencies = get_dependencies()
    query = request.args.get("q", "")
    limit = request.args.get("limit", "20")
    try:
        parsed_limit = max(1, min(int(limit), 50))
    except ValueError:
        parsed_limit = 20
    result = dependencies.coin_directory.search(query, limit=parsed_limit)
    return jsonify({"ok": True, **result})


@bp.get("/api/strategies")
def api_strategies():
    return jsonify({"ok": True, "strategies": strategy_options()})


@bp.get("/api/profiles")
def api_profiles():
    store = get_dependencies().store
    profile_id = store.resolve_profile_id(request.args.get("profile_id"))
    return jsonify(
        {
            "ok": True,
            "active_profile_id": profile_id,
            "profiles": store.list_profiles(),
            "settings": store.profile_settings(profile_id),
        }
    )


@bp.post("/api/profiles")
def api_profiles_create():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    try:
        profile_id = dependencies.store.create_profile(str(payload.get("display_name", "")))
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return jsonify(
        {
            "ok": True,
            "active_profile_id": profile_id,
            "profiles": dependencies.store.list_profiles(),
            "settings": dependencies.store.profile_settings(profile_id),
        }
    )


@bp.post("/api/profiles/<int:profile_id>/settings")
def api_profile_settings(profile_id: int):
    store = get_dependencies().store
    payload = request.get_json(silent=True) or {}
    settings = payload.get("settings", {})
    if not isinstance(settings, dict):
        return jsonify({"ok": False, "error": "Settings must be an object."}), 400
    try:
        for key, value in settings.items():
            store.save_profile_setting(profile_id, str(key), str(value))
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    resolved_profile_id = store.resolve_profile_id(profile_id)
    return jsonify(
        {
            "ok": True,
            "active_profile_id": resolved_profile_id,
            "profiles": store.list_profiles(),
            "settings": store.profile_settings(resolved_profile_id),
        }
    )


@bp.get("/api/portfolio")
def api_portfolio():
    dependencies = get_dependencies()
    profile_id = dependencies.store.resolve_profile_id(request.args.get("profile_id"))
    return jsonify(_portfolio_response(dependencies, profile_id))


@bp.post("/api/portfolio/holdings")
def api_portfolio_holding_save():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    profile_id = dependencies.store.resolve_profile_id(payload.get("profile_id"))
    try:
        holding = normalize_holding_input(
            payload.get("coin"),
            payload.get("quantity"),
            payload.get("average_cost_usd"),
        )
        dependencies.store.set_portfolio_holding(
            profile_id=profile_id,
            coin_id=str(holding["coin"]),
            quantity=float(holding["quantity"]),
            average_cost_usd=float(holding["average_cost_usd"]),
        )
    except (PortfolioError, PriceServiceError, ValueError) as exc:
        message = exc.message if isinstance(exc, (PortfolioError, PriceServiceError)) else str(exc)
        status_code = exc.status_code if isinstance(exc, PriceServiceError) else 400
        return jsonify({"ok": False, "error": message}), status_code

    return jsonify(_portfolio_response(dependencies, profile_id))


def _portfolio_response(dependencies: CryptoTrackerDependencies, profile_id: int) -> dict[str, Any]:
    holdings = dependencies.store.list_portfolio_holdings(profile_id)
    price_points: dict[str, dict[str, Any] | None] = {}
    for holding in holdings:
        coin_id = str(holding["coin"])
        try:
            price_points[coin_id] = dependencies.price_service.fetch_current_price(coin_id)
        except PriceServiceError as exc:
            fallback = dependencies.store.latest_price(coin_id)
            price_points[coin_id] = {**fallback, "error": exc.message} if fallback else {"coin": coin_id, "error": exc.message}

    summary = build_portfolio_summary(
        holdings=holdings,
        price_points=price_points,
        transactions=dependencies.store.list_portfolio_transactions(profile_id),
    )
    return {"ok": True, "active_profile_id": profile_id, "portfolio": summary}


@bp.get("/api/export/<dataset>")
def api_export(dataset: str):
    store = get_dependencies().store
    coin_id = request.args.get("coin")
    profile_id = request.args.get("profile_id")
    try:
        normalized_dataset = normalize_export_dataset(dataset)
        rows = store.export_rows(normalized_dataset, coin_id=coin_id, profile_id=profile_id)
    except (ExportError, ValueError) as exc:
        message = exc.message if isinstance(exc, ExportError) else str(exc)
        return jsonify({"ok": False, "error": message}), 400

    suffix = f"-{coin_id.strip().lower()}" if coin_id else ""
    csv_body = rows_to_csv(normalized_dataset, rows)
    return Response(
        csv_body,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=crypto-tracker-{normalized_dataset}{suffix}.csv"},
    )


@bp.get("/api/report")
def api_report():
    store = get_dependencies().store
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"]).strip().lower()
    profile_id = store.resolve_profile_id(request.args.get("profile_id"))
    report = build_markdown_report(
        coin_id=coin_id,
        metrics=store.prediction_metrics(coin_id),
        accuracy=store.guess_scoreboard(coin_id, profile_id=profile_id),
        game_sessions=store.export_rows("game_sessions", coin_id=coin_id, profile_id=profile_id, limit=100),
        alert_events=store.list_alert_events(coin_id, limit=50),
    )
    return Response(
        report,
        mimetype="text/markdown",
        headers={"Content-Disposition": f"attachment; filename=crypto-tracker-report-{coin_id}.md"},
    )


@bp.get("/api/watchlist")
def api_watchlist():
    return jsonify({"ok": True, "watchlist": get_dependencies().store.list_watchlist()})


@bp.post("/api/watchlist")
def api_watchlist_add():
    store = get_dependencies().store
    payload = request.get_json(silent=True) or {}
    coin_id = payload.get("coin", "")
    try:
        store.add_watchlist_coin(str(coin_id))
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return jsonify({"ok": True, "watchlist": store.list_watchlist()})


@bp.delete("/api/watchlist/<coin_id>")
def api_watchlist_remove(coin_id: str):
    store = get_dependencies().store
    store.remove_watchlist_coin(coin_id)
    return jsonify({"ok": True, "watchlist": store.list_watchlist()})


@bp.get("/api/watchlist/prices")
def api_watchlist_prices():
    dependencies = get_dependencies()
    rows = []
    for item in dependencies.store.list_watchlist():
        try:
            price_point = dependencies.price_service.fetch_current_price(item["id"])
            if price_point.get("stale"):
                current_app.logger.warning(
                    "Using stale watchlist price for %s: %s",
                    item["id"],
                    price_point.get("source_error"),
                )
            dependencies.store.resolve_pending_guesses(
                price_point["coin"],
                price_point["price_usd"],
                point_id=price_point["fetched_at"],
            )
            dependencies.store.resolve_pending_predictions(
                price_point["coin"],
                price_point["price_usd"],
                point_id=price_point["fetched_at"],
            )
            triggered_alerts = _evaluate_alerts_for_price(price_point)
            _coin_id, history = dependencies.price_service.get_history(item["id"])
            row = format_watchlist_price(item, price_point, classify_direction(history))
            row["triggered_alerts"] = len(triggered_alerts)
            rows.append(row)
        except PriceServiceError as exc:
            rows.append(format_watchlist_price(item, dependencies.store.latest_price(item["id"]), error=exc.message))
    return jsonify({"ok": True, "watchlist": rows})


@bp.get("/api/alerts")
def api_alerts():
    store = get_dependencies().store
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    normalized_coin_id = coin_id.strip().lower()
    return jsonify(
        {
            "ok": True,
            "coin": normalized_coin_id,
            "types": alert_type_options(),
            "rules": store.list_alert_rules(normalized_coin_id),
            "events": store.list_alert_events(normalized_coin_id),
        }
    )


@bp.post("/api/alerts")
def api_alerts_add():
    store = get_dependencies().store
    payload = request.get_json(silent=True) or {}
    coin_id = str(payload.get("coin", DEFAULT_COINS[0]["id"])).strip().lower()
    try:
        rule_type = normalize_alert_type(payload.get("type"))
        threshold = validate_alert_threshold(rule_type, payload.get("threshold"))
        store.create_alert_rule(coin_id, rule_type, threshold)
    except (AlertError, ValueError) as exc:
        message = exc.message if isinstance(exc, AlertError) else str(exc)
        return jsonify({"ok": False, "coin": coin_id, "error": message}), 400
    return jsonify(
        {
            "ok": True,
            "coin": coin_id,
            "types": alert_type_options(),
            "rules": store.list_alert_rules(coin_id),
            "events": store.list_alert_events(coin_id),
        }
    )


@bp.delete("/api/alerts/<int:rule_id>")
def api_alerts_remove(rule_id: int):
    store = get_dependencies().store
    store.delete_alert_rule(rule_id)
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"]).strip().lower()
    return jsonify(
        {
            "ok": True,
            "coin": coin_id,
            "types": alert_type_options(),
            "rules": store.list_alert_rules(coin_id),
            "events": store.list_alert_events(coin_id),
        }
    )


@bp.post("/api/alerts/events/clear")
def api_alerts_clear():
    store = get_dependencies().store
    payload = request.get_json(silent=True) or {}
    coin_id = str(payload.get("coin", DEFAULT_COINS[0]["id"])).strip().lower()
    cleared = store.acknowledge_alert_events(coin_id)
    return jsonify(
        {
            "ok": True,
            "coin": coin_id,
            "cleared": cleared,
            "types": alert_type_options(),
            "rules": store.list_alert_rules(coin_id),
            "events": store.list_alert_events(coin_id),
        }
    )


@bp.get("/api/price")
def api_price():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    try:
        price_point = dependencies.price_service.fetch_current_price(coin_id)
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code
    if price_point.get("stale"):
        current_app.logger.warning("Using stale price for %s: %s", price_point["coin"], price_point.get("source_error"))
    dependencies.accuracy_tracker.resolve(
        coin_id=price_point["coin"],
        current_price=price_point["price_usd"],
        point_id=price_point["fetched_at"],
    )
    dependencies.store.resolve_pending_guesses(
        price_point["coin"],
        price_point["price_usd"],
        point_id=price_point["fetched_at"],
    )
    dependencies.store.resolve_pending_predictions(
        price_point["coin"],
        price_point["price_usd"],
        point_id=price_point["fetched_at"],
    )
    triggered_alerts = _evaluate_alerts_for_price(price_point)
    if dependencies.trading_game.is_active_for(price_point["coin"]):
        _coin, history = dependencies.price_service.get_history(price_point["coin"])
        strategy_decision = decide_direction(dependencies.trading_game.model_strategy, history)
        if strategy_decision["direction"] != "hold":
            dependencies.trading_game.model_step(
                current_price=price_point["price_usd"],
                direction=strategy_decision["direction"],
                point_id=price_point["fetched_at"],
            )
    return jsonify({"ok": True, **price_point, "alerts": triggered_alerts})


@bp.get("/api/history")
def api_history():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    range_name = request.args.get("range", "1d").lower()
    try:
        normalized_coin_id, _history = dependencies.price_service.get_history(coin_id)
        since = since_for_range(range_name)
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code

    stale = False
    backfill_error = None
    if range_name != "live":
        try:
            dependencies.market_history.ensure_backfill_for_range(normalized_coin_id, range_name)
        except PriceServiceError as exc:
            stale = True
            backfill_error = exc.message

    history = dependencies.store.get_price_history(normalized_coin_id, since=since)
    return jsonify(
        {
            "ok": True,
            "coin": normalized_coin_id,
            "range": range_name,
            "prices": history,
            "stale": stale,
            "error": backfill_error,
        }
    )


@bp.get("/api/chart")
def api_chart():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    range_name = request.args.get("range", "1d").lower()
    compare = request.args.get("compare", "")
    try:
        normalized_coin_id, _history = dependencies.price_service.get_history(coin_id)
        comparison_coins = parse_comparison_coins(compare, normalized_coin_id)
        since = since_for_range(range_name)
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code

    stale = False
    backfill_error = None
    if range_name != "live":
        try:
            dependencies.market_history.ensure_backfill_for_range(normalized_coin_id, range_name)
        except PriceServiceError as exc:
            stale = True
            backfill_error = exc.message

    history = dependencies.store.get_price_history(normalized_coin_id, since=since)
    comparisons = {}
    for comparison_coin in comparison_coins:
        try:
            dependencies.price_service.get_history(comparison_coin)
            if range_name != "live":
                try:
                    dependencies.market_history.ensure_backfill_for_range(comparison_coin, range_name)
                except PriceServiceError:
                    pass
            comparisons[comparison_coin] = dependencies.store.get_price_history(comparison_coin, since=since)
        except PriceServiceError:
            comparisons[comparison_coin] = []

    overlays = alert_event_overlays(
        dependencies.store.list_alert_events(normalized_coin_id, limit=12, include_acknowledged=True)
    )
    overlays.extend(prediction_overlays(dependencies.store.list_chart_predictions(normalized_coin_id, since=since)))
    return jsonify(
        build_chart_payload(
            coin_id=normalized_coin_id,
            range_name=range_name,
            prices=history,
            overlays=overlays,
            comparisons=comparisons,
            stale=stale,
            error=backfill_error,
        )
    )


@bp.get("/api/briefing")
def api_briefing():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    range_name = request.args.get("range", "1h").lower()
    try:
        normalized_coin_id = normalize_coin_id(coin_id)
        since = since_for_range(range_name)
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code

    history = dependencies.store.get_price_history(normalized_coin_id, since=since)
    latest_point_id = str(history[-1]["fetched_at"]) if history else None
    cached = dependencies.store.get_cached_briefing(normalized_coin_id, range_name, latest_point_id)
    if cached is not None:
        return jsonify({"ok": True, "cached": True, **cached})

    briefing = build_market_briefing(
        coin_id=normalized_coin_id,
        range_name=range_name,
        history=history,
        prediction_metrics=dependencies.store.prediction_metrics(normalized_coin_id, since=since),
        alert_events=dependencies.store.list_alert_events(normalized_coin_id, limit=12),
    )
    dependencies.store.save_briefing(normalized_coin_id, range_name, briefing, latest_point_id)
    return jsonify({"ok": True, "cached": False, **briefing})


@bp.get("/api/prediction")
def api_prediction():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    profile_id = dependencies.store.resolve_profile_id(request.args.get("profile_id"))
    try:
        normalized_coin_id, history = dependencies.price_service.get_history(coin_id)
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code

    lstm_prediction = predict_trained_lstm_or_fallback(history, normalized_coin_id, dependencies.model_dir)
    classifier_prediction = classify_direction(history)
    latest_point = history[-1] if history else None
    if latest_point:
        dependencies.store.record_prediction(
            coin_id=normalized_coin_id,
            model=lstm_prediction["model"],
            status=lstm_prediction["status"],
            point_id=latest_point["fetched_at"],
            input_price_usd=latest_point["price_usd"],
            prediction=lstm_prediction,
        )
        dependencies.store.record_prediction(
            coin_id=normalized_coin_id,
            model="momentum_classifier",
            status=classifier_prediction["status"],
            point_id=latest_point["fetched_at"],
            input_price_usd=latest_point["price_usd"],
            prediction=classifier_prediction,
        )
    if classifier_prediction["status"] == "ready" and history:
        dependencies.accuracy_tracker.record(
            source="classifier",
            coin_id=normalized_coin_id,
            direction=classifier_prediction["direction"],
            price_at_prediction=latest_point["price_usd"],
            point_id=f"profile:{profile_id}:classifier:{latest_point['fetched_at']}",
        )
        dependencies.store.save_guess(
            source="classifier",
            coin_id=normalized_coin_id,
            direction=classifier_prediction["direction"],
            price_at_prediction=latest_point["price_usd"],
            point_id=f"profile:{profile_id}:classifier:{latest_point['fetched_at']}",
            profile_id=profile_id,
        )

    return jsonify(
        {
            "ok": True,
            "coin": normalized_coin_id,
            "lstm": lstm_prediction,
            "classifier": classifier_prediction,
        }
    )


@bp.get("/api/model-metrics")
def api_model_metrics():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    range_name = request.args.get("range", "30d").lower()
    try:
        normalized_coin_id, _history = dependencies.price_service.get_history(coin_id)
        since = since_for_range(range_name)
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code

    return jsonify(
        {
            "ok": True,
            "coin": normalized_coin_id,
            "range": range_name,
            "metrics": dependencies.store.prediction_metrics(normalized_coin_id, since=since),
        }
    )


@bp.post("/api/lstm/train")
def api_lstm_train():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    coin_id = payload.get("coin", DEFAULT_COINS[0]["id"])
    epochs = payload.get("epochs", 25)
    lookback = payload.get("lookback", 7)
    try:
        normalized_coin_id, history = dependencies.price_service.get_history(coin_id)
        result = train_lstm_model(
            history=history,
            coin_id=normalized_coin_id,
            model_dir=dependencies.model_dir,
            epochs=int(epochs),
            lookback=int(lookback),
        )
    except (PriceServiceError, ValueError) as exc:
        message = exc.message if isinstance(exc, PriceServiceError) else str(exc)
        status = exc.status_code if isinstance(exc, PriceServiceError) else 400
        return jsonify({"ok": False, "coin": coin_id, "error": message}), status

    status_code = 200 if result.get("ok") else 503 if result.get("status") == "unavailable" else 409
    return jsonify({"coin": normalized_coin_id, **result}), status_code


@bp.post("/api/backtest")
def api_backtest():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    coin_id = payload.get("coin", DEFAULT_COINS[0]["id"])
    range_name = str(payload.get("range", "30d")).lower()
    starting_cash = payload.get("starting_cash", 10000)
    starting_coins = payload.get("starting_coins", 0)
    lookback = payload.get("lookback", 5)
    strategy = payload.get("strategy", "classifier")
    try:
        normalized_strategy = normalize_strategy(strategy)
        normalized_coin_id, _history = dependencies.price_service.get_history(coin_id)
        since = since_for_range(range_name)
        if range_name != "live":
            try:
                dependencies.market_history.ensure_backfill_for_range(normalized_coin_id, range_name)
            except PriceServiceError:
                pass
        history = dependencies.store.get_price_history(normalized_coin_id, since=since)
        result = run_backtest(
            history,
            starting_cash=float(starting_cash),
            starting_coins=float(starting_coins),
            lookback=int(lookback),
            strategy=normalized_strategy,
        )
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code
    except (BacktestError, StrategyError, ValueError) as exc:
        message = exc.message if isinstance(exc, (BacktestError, StrategyError)) else str(exc)
        return jsonify({"ok": False, "coin": coin_id, "error": message}), 400

    return jsonify({"ok": True, "coin": normalized_coin_id, "range": range_name, "strategy": normalized_strategy, "backtest": result})


@bp.post("/api/guess")
def api_guess():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    coin_id = payload.get("coin", DEFAULT_COINS[0]["id"])
    direction = payload.get("direction", "")
    profile_id = dependencies.store.resolve_profile_id(payload.get("profile_id"))

    try:
        normalized_coin_id, history = dependencies.price_service.get_history(coin_id)
        if not history:
            return jsonify({"ok": False, "coin": normalized_coin_id, "error": "Waiting for a price before guessing."}), 409
        latest_point = history[-1]
        record = dependencies.accuracy_tracker.record(
            source="user",
            coin_id=normalized_coin_id,
            direction=direction,
            price_at_prediction=latest_point["price_usd"],
            point_id=f"profile:{profile_id}:user:{latest_point['fetched_at']}:{direction}",
        )
        dependencies.store.save_guess(
            source="user",
            coin_id=normalized_coin_id,
            direction=direction,
            price_at_prediction=latest_point["price_usd"],
            point_id=f"profile:{profile_id}:user:{latest_point['fetched_at']}:{direction}",
            profile_id=profile_id,
        )
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code
    except AccuracyTrackerError as exc:
        return jsonify({"ok": False, "coin": coin_id, "error": exc.message}), 400

    return jsonify(
        {
            "ok": True,
            "coin": normalized_coin_id,
            "record": record,
            "accuracy": dependencies.store.guess_scoreboard(normalized_coin_id, profile_id=profile_id),
        }
    )


@bp.get("/api/accuracy")
def api_accuracy():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    profile_id = dependencies.store.resolve_profile_id(request.args.get("profile_id"))
    try:
        normalized_coin_id, _history = dependencies.price_service.get_history(coin_id)
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code
    return jsonify(
        {
            "ok": True,
            "coin": normalized_coin_id,
            "accuracy": dependencies.store.guess_scoreboard(normalized_coin_id, profile_id=profile_id),
        }
    )


def _evaluate_alerts_for_price(price_point: dict) -> list[dict]:
    dependencies = get_dependencies()
    coin_id = price_point["coin"]
    rules = dependencies.store.list_alert_rules(coin_id, enabled_only=True)
    if not rules:
        return []

    history = dependencies.store.get_price_history(coin_id)
    previous_price = history[-2]["price_usd"] if len(history) >= 2 else None
    classifier_prediction = classify_direction(history)
    current_direction = classifier_prediction.get("direction") if classifier_prediction.get("status") == "ready" else None
    previous_direction = dependencies.store.latest_prediction_direction(
        coin_id,
        model="momentum_classifier",
        exclude_point_id=price_point.get("fetched_at"),
    )
    alert_events = evaluate_alert_rules(
        rules=rules,
        current_price=price_point["price_usd"],
        previous_price=previous_price,
        current_direction=current_direction,
        previous_direction=previous_direction,
        timestamp=price_point.get("fetched_at") or "",
    )
    inserted_events = []
    for event in alert_events:
        inserted = dependencies.store.record_alert_event(
            rule_id=event["rule_id"],
            coin_id=event["coin"],
            rule_type=event["type"],
            message=event["message"],
            trigger_key=event["trigger_key"],
            price_usd=event["price_usd"],
        )
        if inserted:
            inserted_events.append(event)

    if classifier_prediction.get("status") == "ready":
        dependencies.store.record_prediction(
            coin_id=coin_id,
            model="momentum_classifier",
            status=classifier_prediction["status"],
            point_id=price_point.get("fetched_at"),
            input_price_usd=price_point["price_usd"],
            prediction=classifier_prediction,
        )

    return inserted_events


def latest_price_point(coin_id: str):
    dependencies = get_dependencies()
    normalized_coin_id, history = dependencies.price_service.get_history(coin_id)
    if not history:
        raise GameError("Waiting for a price before using the game.")
    return normalized_coin_id, history[-1]


@bp.get("/api/game")
def api_game():
    dependencies = get_dependencies()
    coin_id = request.args.get("coin", DEFAULT_COINS[0]["id"])
    lookup_coin_id = (
        dependencies.trading_game.coin_id
        if dependencies.trading_game.active and dependencies.trading_game.coin_id
        else coin_id
    )
    try:
        _normalized_coin_id, latest_point = latest_price_point(lookup_coin_id)
        snapshot = dependencies.trading_game.snapshot(current_price=latest_point["price_usd"])
    except (PriceServiceError, GameError):
        snapshot = dependencies.trading_game.snapshot()
    return jsonify({"ok": True, "game": snapshot})


@bp.post("/api/game/start")
def api_game_start():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    coin_id = payload.get("coin", DEFAULT_COINS[0]["id"])
    starting_cash = payload.get("starting_cash", 10000)
    starting_coins = payload.get("starting_coins", 0)
    strategy = payload.get("strategy", "classifier")
    profile_id = dependencies.store.resolve_profile_id(payload.get("profile_id"))

    try:
        normalized_strategy = normalize_strategy(strategy)
        normalized_coin_id, latest_point = latest_price_point(coin_id)
        snapshot = dependencies.trading_game.start(
            coin_id=normalized_coin_id,
            current_price=latest_point["price_usd"],
            starting_cash=starting_cash,
            starting_coins=starting_coins,
            model_strategy=normalized_strategy,
        )
        dependencies.active_game_session_id = dependencies.store.create_game_session(
            coin_id=normalized_coin_id,
            starting_cash=float(starting_cash),
            starting_coins=float(starting_coins),
            snapshot=snapshot,
            strategy=normalized_strategy,
            profile_id=profile_id,
        )
    except PriceServiceError as exc:
        return jsonify({"ok": False, "coin": exc.coin_id or coin_id, "error": exc.message}), exc.status_code
    except GameError as exc:
        return jsonify({"ok": False, "coin": coin_id, "error": exc.message}), 400
    except StrategyError as exc:
        return jsonify({"ok": False, "coin": coin_id, "error": exc.message}), 400

    return jsonify({"ok": True, "game": snapshot})


@bp.post("/api/game/stop")
def api_game_stop():
    dependencies = get_dependencies()
    if dependencies.active_game_session_id is not None and dependencies.trading_game.active:
        snapshot = dependencies.trading_game.snapshot()
        dependencies.store.complete_game_session(dependencies.active_game_session_id, snapshot)
    dependencies.active_game_session_id = None
    return jsonify({"ok": True, "game": dependencies.trading_game.stop()})


@bp.post("/api/game/buy")
def api_game_buy():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    try:
        _normalized_coin_id, latest_point = latest_price_point(
            dependencies.trading_game.coin_id or payload.get("coin", DEFAULT_COINS[0]["id"])
        )
        snapshot = dependencies.trading_game.buy(amount_usd=payload.get("amount_usd", 0), current_price=latest_point["price_usd"])
    except (PriceServiceError, GameError) as exc:
        message = exc.message if isinstance(exc, GameError) else exc.message
        status_code = 400 if isinstance(exc, GameError) else exc.status_code
        return jsonify({"ok": False, "error": message}), status_code
    return jsonify({"ok": True, "game": snapshot})


@bp.post("/api/game/sell")
def api_game_sell():
    dependencies = get_dependencies()
    payload = request.get_json(silent=True) or {}
    try:
        _normalized_coin_id, latest_point = latest_price_point(
            dependencies.trading_game.coin_id or payload.get("coin", DEFAULT_COINS[0]["id"])
        )
        snapshot = dependencies.trading_game.sell(coin_amount=payload.get("coin_amount", 0), current_price=latest_point["price_usd"])
    except (PriceServiceError, GameError) as exc:
        message = exc.message if isinstance(exc, GameError) else exc.message
        status_code = 400 if isinstance(exc, GameError) else exc.status_code
        return jsonify({"ok": False, "error": message}), status_code
    return jsonify({"ok": True, "game": snapshot})


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8000)
