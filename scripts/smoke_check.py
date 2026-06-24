from __future__ import annotations

import importlib
import py_compile
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def compile_legacy_scripts() -> None:
    for script_name in (
        "app.py",
        "crypto_tracker/accuracy.py",
        "crypto_tracker/alerts.py",
        "crypto_tracker/backtesting.py",
        "crypto_tracker/briefing.py",
        "crypto_tracker/coin_directory.py",
        "crypto_tracker/exporting.py",
        "crypto_tracker/game.py",
        "crypto_tracker/market_history.py",
        "crypto_tracker/models/lstm.py",
        "crypto_tracker/prediction.py",
        "crypto_tracker/price_service.py",
        "crypto_tracker/storage.py",
        "crypto_tracker/strategies.py",
        "crypto_tracker/watchlist.py",
        "scripts/quality_check.py",
        "crypto_data_collector.py",
        "crypto_price_visualizer.py",
    ):
        py_compile.compile(str(REPO_ROOT / script_name), doraise=True)


def import_runtime_dependencies() -> None:
    for module_name in ("flask", "requests", "pandas", "matplotlib"):
        importlib.import_module(module_name)
    importlib.import_module("crypto_tracker.accuracy")
    importlib.import_module("crypto_tracker.alerts")
    importlib.import_module("crypto_tracker.backtesting")
    importlib.import_module("crypto_tracker.briefing")
    importlib.import_module("crypto_tracker.coin_directory")
    importlib.import_module("crypto_tracker.exporting")
    importlib.import_module("crypto_tracker.game")
    importlib.import_module("crypto_tracker.market_history")
    importlib.import_module("crypto_tracker.models.lstm")
    importlib.import_module("crypto_tracker.prediction")
    importlib.import_module("crypto_tracker.price_service")
    importlib.import_module("crypto_tracker.storage")
    importlib.import_module("crypto_tracker.strategies")
    importlib.import_module("crypto_tracker.watchlist")


def main() -> None:
    compile_legacy_scripts()
    import_runtime_dependencies()
    print("Docker baseline smoke check passed.")


if __name__ == "__main__":
    main()
