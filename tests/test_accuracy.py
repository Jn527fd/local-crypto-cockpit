from __future__ import annotations

import unittest

from crypto_tracker.accuracy import AccuracyTracker, AccuracyTrackerError


class AccuracyTrackerTests(unittest.TestCase):
    def test_records_and_resolves_correct_guess(self) -> None:
        tracker = AccuracyTracker()
        tracker.record("user", "bitcoin", "up", 100, point_id="a")
        resolved = tracker.resolve("bitcoin", 105, point_id="b")

        self.assertEqual(len(resolved), 1)
        self.assertTrue(resolved[0]["correct"])
        self.assertEqual(resolved[0]["actual_direction"], "up")

    def test_records_and_resolves_missed_guess(self) -> None:
        tracker = AccuracyTracker()
        tracker.record("user", "bitcoin", "up", 100, point_id="a")
        tracker.resolve("bitcoin", 95, point_id="b")
        summary = tracker.summary("user", "bitcoin")

        self.assertEqual(summary["resolved"], 1)
        self.assertEqual(summary["correct"], 0)
        self.assertEqual(summary["accuracy"], 0.0)

    def test_does_not_resolve_against_same_point(self) -> None:
        tracker = AccuracyTracker()
        tracker.record("classifier", "bitcoin", "down", 100, point_id="a")
        resolved = tracker.resolve("bitcoin", 95, point_id="a")

        self.assertEqual(resolved, [])
        self.assertEqual(tracker.summary("classifier", "bitcoin")["pending"], 1)

    def test_deduplicates_source_coin_and_point_id(self) -> None:
        tracker = AccuracyTracker()
        first = tracker.record("classifier", "bitcoin", "up", 100, point_id="a")
        second = tracker.record("classifier", "bitcoin", "down", 100, point_id="a")

        self.assertEqual(first["id"], second["id"])
        self.assertEqual(tracker.summary("classifier", "bitcoin")["total"], 1)

    def test_rejects_invalid_direction(self) -> None:
        tracker = AccuracyTracker()

        with self.assertRaises(AccuracyTrackerError):
            tracker.record("user", "bitcoin", "sideways", 100)


if __name__ == "__main__":
    unittest.main()
