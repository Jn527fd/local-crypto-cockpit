from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PYTHON_FILES = [
    "app.py",
    "crypto_tracker/accuracy.py",
    "crypto_tracker/alerts.py",
    "crypto_tracker/backtesting.py",
    "crypto_tracker/briefing.py",
    "crypto_tracker/charting.py",
    "crypto_tracker/coin_directory.py",
    "crypto_tracker/exporting.py",
    "crypto_tracker/game.py",
    "crypto_tracker/market_history.py",
    "crypto_tracker/models/lstm.py",
    "crypto_tracker/prediction.py",
    "crypto_tracker/portfolio.py",
    "crypto_tracker/price_service.py",
    "crypto_tracker/storage.py",
    "crypto_tracker/strategies.py",
    "crypto_tracker/watchlist.py",
    "scripts/smoke_check.py",
    "tests_browser/test_main_ui.py",
    "crypto_data_collector.py",
    "crypto_price_visualizer.py",
]


def run(command: list[str], label: str) -> None:
    print(f"==> {label}")
    subprocess.run(command, cwd=REPO_ROOT, check=True)


def module_available(python: str, module_name: str) -> bool:
    result = subprocess.run(
        [python, "-c", f"import {module_name}"],
        cwd=REPO_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def main() -> None:
    python = sys.executable
    node = os.getenv("NODE_BINARY") or shutil.which("node")
    run([python, "-m", "unittest", "discover", "-s", "tests"], "unit tests")
    run([python, "-m", "py_compile", *PYTHON_FILES], "python compile")
    if node:
        run([node, "--check", "static/app.js"], "javascript syntax")
    else:
        print("==> javascript syntax skipped: node not found")

    ruff = [python, "-m", "ruff"]
    try:
        subprocess.run([*ruff, "--version"], cwd=REPO_ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        print("==> ruff skipped: module not installed")
    else:
        run([*ruff, "check", "."], "ruff lint")

    mypy = [python, "-m", "mypy"]
    try:
        subprocess.run([*mypy, "--version"], cwd=REPO_ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        print("==> mypy skipped: module not installed")
    else:
        run([*mypy, "app.py", "crypto_tracker", "scripts"], "mypy type check")

    if module_available(python, "playwright"):
        run([python, "-m", "unittest", "discover", "-s", "tests_browser"], "browser tests")
    else:
        print("==> browser tests skipped: Playwright is not installed")


if __name__ == "__main__":
    main()
