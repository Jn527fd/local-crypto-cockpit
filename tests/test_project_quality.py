from __future__ import annotations

import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


class ProjectQualityTests(unittest.TestCase):
    def test_release_quality_files_exist(self) -> None:
        for path in (
            "Makefile",
            "scripts/quality_check.py",
            "ruff.toml",
            "mypy.ini",
            ".github/workflows/ci.yml",
            "docs/architecture.md",
            "docs/dashboard-preview.svg",
            "production_upgrade_plan.md",
        ):
            self.assertTrue((REPO_ROOT / path).exists(), path)

    def test_architecture_doc_names_core_modules(self) -> None:
        architecture = (REPO_ROOT / "docs" / "architecture.md").read_text(encoding="utf-8")

        self.assertIn("crypto_tracker/price_service.py", architecture)
        self.assertIn("SQLite", architecture)
        self.assertIn("Docker Compose", architecture)

    def test_production_upgrade_plan_contains_launch_sections(self) -> None:
        plan = (REPO_ROOT / "production_upgrade_plan.md").read_text(encoding="utf-8")

        self.assertIn("Product Vision", plan)
        self.assertIn("Whole-Project Review", plan)
        self.assertIn("Launch-Readiness Checklist", plan)


if __name__ == "__main__":
    unittest.main()
