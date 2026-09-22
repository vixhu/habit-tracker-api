import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.schedule import (
    classify_completion,
    is_due_on,
    rate_between,
    streak_pair,
)


TODAY = date(2026, 9, 22)  # Tuesday


def habit(**overrides):
    base = {
        "frequency_type": "daily",
        "frequency_value": 1,
        "frequency_days": None,
        "target_count": 1,
        "quantity_target": None,
        "is_active": 1,
        "is_archived": 0,
        "start_date": None,
        "end_date": None,
    }
    base.update(overrides)
    return base


def done(day: str, **extra):
    row = {"completion_date": day, "status": "done", "quantity_logged": None}
    row.update(extra)
    return row


class ScheduleTests(unittest.TestCase):
    def test_custom_days_use_monday_as_one(self):
        row = habit(frequency_type="custom_days", frequency_days="1,2,3,4,5")
        self.assertTrue(is_due_on(row, TODAY))
        self.assertFalse(is_due_on(row, date(2026, 9, 26)))  # Saturday

    def test_streak_breaks_on_a_gap_and_ignores_an_open_today(self):
        row = habit()
        rows = [done("2026-09-20"), done("2026-09-21")]
        current, best = streak_pair(row, rows, TODAY)
        self.assertEqual(current, 2)
        self.assertEqual(best, 2)

    def test_skipped_does_not_break_or_increment(self):
        row = habit()
        rows = [
            done("2026-09-20"),
            done("2026-09-21", status="skipped"),
            done("2026-09-22"),
        ]
        current, best = streak_pair(row, rows, TODAY)
        self.assertEqual(current, 2)
        self.assertEqual(best, 2)

    def test_partial_below_target_does_not_break(self):
        row = habit(quantity_target=8)
        completion = done("2026-09-21", status="partial", quantity_logged=3)
        self.assertEqual(classify_completion(row, completion), "neutral")
        current, _best = streak_pair(
            row,
            [done("2026-09-20", status="done", quantity_logged=8), completion, done("2026-09-22", quantity_logged=8)],
            TODAY,
        )
        self.assertEqual(current, 2)

    def test_partial_meeting_target_counts_as_done(self):
        row = habit(quantity_target=8)
        completion = done("2026-09-22", status="partial", quantity_logged=8)
        self.assertEqual(classify_completion(row, completion), "done")

    def test_gap_breaks_streak(self):
        row = habit()
        rows = [done("2026-09-18"), done("2026-09-20"), done("2026-09-21")]
        current, best = streak_pair(row, rows, TODAY)
        self.assertEqual(current, 2)
        self.assertEqual(best, 2)

    def test_weekly_quota_met_is_not_due_again(self):
        row = habit(frequency_type="times_per_week", frequency_value=2)
        by_date = {
            date(2026, 9, 21): done("2026-09-21"),
            date(2026, 9, 22): done("2026-09-22"),
        }
        self.assertTrue(is_due_on(row, TODAY, by_date))
        self.assertFalse(is_due_on(row, date(2026, 9, 23), by_date))

    def test_rate_is_a_fraction(self):
        row = habit()
        rows = [done("2026-09-21"), done("2026-09-22")]
        rate = rate_between(row, rows, TODAY, 2)
        self.assertEqual(rate, 1.0)


if __name__ == "__main__":
    unittest.main()
