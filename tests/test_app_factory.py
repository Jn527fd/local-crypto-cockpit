from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

try:
    from app import create_app

    HAS_FLASK = True
except ModuleNotFoundError as exc:
    if exc.name != "flask":
        raise
    create_app = None
    HAS_FLASK = False


@unittest.skipUnless(HAS_FLASK, "Flask is not installed in this Python environment")
class AppFactoryTests(unittest.TestCase):
    def test_create_app_uses_temporary_database_without_default_data_file(self) -> None:
        default_db = Path("data") / "crypto_tracker.db"
        default_db_signature_before = _file_signature(default_db)
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "factory-test.db"
            flask_app = create_app({"TESTING": True, "DATABASE_PATH": str(db_path)})

            self.assertTrue(db_path.exists())
            self.assertEqual(_file_signature(default_db), default_db_signature_before)

            client = flask_app.test_client()
            health = client.get("/health")
            profiles = client.get("/api/profiles")

            self.assertEqual(health.status_code, 200)
            self.assertTrue(health.get_json()["ok"])
            self.assertEqual(profiles.status_code, 200)
            self.assertEqual(profiles.get_json()["profiles"][0]["display_name"], "Local User")

    def test_factory_apps_have_isolated_storage(self) -> None:
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_app = create_app({"TESTING": True, "DATABASE_PATH": str(Path(first_dir) / "first.db")})
            second_app = create_app({"TESTING": True, "DATABASE_PATH": str(Path(second_dir) / "second.db")})

            first_client = first_app.test_client()
            second_client = second_app.test_client()
            first_response = first_client.post("/api/profiles", json={"display_name": "Ada"})
            second_response = second_client.get("/api/profiles")

            self.assertEqual(first_response.status_code, 200)
            self.assertEqual(len(first_response.get_json()["profiles"]), 2)
            self.assertEqual(second_response.status_code, 200)
            self.assertEqual(len(second_response.get_json()["profiles"]), 1)


def _file_signature(path: Path) -> tuple[bool, int | None, int | None]:
    if not path.exists():
        return (False, None, None)
    stat = path.stat()
    return (True, stat.st_size, stat.st_mtime_ns)


if __name__ == "__main__":
    unittest.main()
