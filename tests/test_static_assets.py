from __future__ import annotations

import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


class StaticAssetTests(unittest.TestCase):
    def test_dashboard_tabs_are_present(self) -> None:
        html = (REPO_ROOT / "templates" / "index.html").read_text(encoding="utf-8")

        for tab_id in ("track", "predict", "backtest", "guess", "game"):
            self.assertIn(f'data-tab="{tab_id}"', html)
            self.assertIn(f'data-tab-panel="{tab_id}"', html)
        self.assertIn('id="profileSelect"', html)
        self.assertIn('id="createProfile"', html)
        self.assertIn('id="portfolioValue"', html)
        self.assertIn('id="saveHolding"', html)

    def test_tab_keyboard_navigation_is_wired(self) -> None:
        script = (REPO_ROOT / "static" / "app.js").read_text(encoding="utf-8")

        self.assertIn("function activateTab", script)
        self.assertIn("ArrowRight", script)
        self.assertIn("ArrowLeft", script)
        self.assertIn("moveTabFocus", script)

    def test_portfolio_cockpit_is_wired(self) -> None:
        html = (REPO_ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        script = (REPO_ROOT / "static" / "app.js").read_text(encoding="utf-8")

        self.assertIn('class="portfolio-cockpit"', html)
        self.assertIn("function renderPortfolio", script)
        self.assertIn("fetch(`/api/portfolio?profile_id=", script)
        self.assertIn('fetch("/api/portfolio/holdings"', script)

    def test_interactive_chart_controls_are_wired(self) -> None:
        html = (REPO_ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        script = (REPO_ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (REPO_ROOT / "static" / "styles.css").read_text(encoding="utf-8")

        for element_id in ("chartComparison", "chartZoomIn", "chartZoomOut", "chartResetZoom", "chartScrubber", "chartAnnotations"):
            self.assertIn(f'id="{element_id}"', html)
        self.assertIn("function renderChart(animate = false)", script)
        self.assertIn("function drawCrosshair", script)
        self.assertIn("function renderChartAnnotations", script)
        self.assertIn("new URLSearchParams", script)
        self.assertIn("/api/chart?${params.toString()}", script)
        self.assertIn(".chart-scrubber", css)
        self.assertIn("@media (max-width: 720px)", css)

    def test_market_briefing_card_is_wired(self) -> None:
        html = (REPO_ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        script = (REPO_ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (REPO_ROOT / "static" / "styles.css").read_text(encoding="utf-8")

        for element_id in (
            "briefingState",
            "briefingHeadline",
            "briefingPrice",
            "briefingTrend",
            "briefingRisk",
            "briefingAlerts",
            "briefingConfidence",
        ):
            self.assertIn(f'id="{element_id}"', html)
        self.assertIn("function renderBriefing", script)
        self.assertIn("/api/briefing?${params.toString()}", script)
        self.assertIn(".briefing-grid", css)


if __name__ == "__main__":
    unittest.main()
