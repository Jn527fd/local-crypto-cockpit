from __future__ import annotations

import unittest

from crypto_tracker.alerts import AlertError, evaluate_alert_rules, validate_alert_threshold


class AlertTests(unittest.TestCase):
    def test_price_above_alert_triggers_on_crossing(self) -> None:
        events = evaluate_alert_rules(
            rules=[{"id": 1, "coin": "bitcoin", "type": "above", "threshold": 105}],
            current_price=106,
            previous_price=104,
            current_direction=None,
            previous_direction=None,
            timestamp="2026-06-22T12:00:00+00:00",
        )

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "above")

    def test_price_below_alert_triggers_on_crossing(self) -> None:
        events = evaluate_alert_rules(
            rules=[{"id": 1, "coin": "bitcoin", "type": "below", "threshold": 95}],
            current_price=94,
            previous_price=96,
            current_direction=None,
            previous_direction=None,
            timestamp="2026-06-22T12:00:00+00:00",
        )

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "below")

    def test_percent_change_alert_uses_absolute_move(self) -> None:
        events = evaluate_alert_rules(
            rules=[{"id": 1, "coin": "bitcoin", "type": "percent_change", "threshold": 5}],
            current_price=90,
            previous_price=100,
            current_direction=None,
            previous_direction=None,
            timestamp="2026-06-22T12:00:00+00:00",
        )

        self.assertEqual(len(events), 1)
        self.assertIn("moved -10.00%", events[0]["message"])

    def test_classifier_flip_alert_requires_direction_change(self) -> None:
        events = evaluate_alert_rules(
            rules=[{"id": 1, "coin": "bitcoin", "type": "classifier_flip", "threshold": None}],
            current_price=100,
            previous_price=99,
            current_direction="down",
            previous_direction="up",
            timestamp="2026-06-22T12:00:00+00:00",
        )

        self.assertEqual(len(events), 1)
        self.assertIn("flipped up to down", events[0]["message"])

    def test_threshold_validation_rejects_zero(self) -> None:
        with self.assertRaises(AlertError):
            validate_alert_threshold("above", 0)


if __name__ == "__main__":
    unittest.main()
