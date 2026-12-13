import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from activity import render, validate_dates


class ActivityTests(unittest.TestCase):
    def test_rejects_partial_calendar(self):
        with self.assertRaises(ValueError):
            render(dict(counts=[0], end="2026-12-13"))

    def test_missing_or_repeated_dates(self):
        for date in ["2024-02-28", "2024-03-01"]:
            with self.subTest(date=date), self.assertRaises(ValueError):
                validate_dates([("2024-02-28", 1), (date, 2)])
        validate_dates([("2024-02-28", 1), ("2024-02-29", 0), ("2024-03-01", 2)])

    def test_rejects_invalid_counts(self):
        for value in [-1, True, "1"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                render(dict(counts=[0] * 364 + [value], end="2026-12-13"))

    def test_leap_year_and_partial_weeks(self):
        snapshot = dict(counts=[0] * 365 + [13], end="2024-12-31", projects=1,
                        stars=0, repos={})
        with tempfile.TemporaryDirectory() as tmp:
            with patch("activity.Path", side_effect=lambda name: Path(tmp) / name):
                render(snapshot)
            root = ElementTree.parse(Path(tmp) / "assets/activity.svg")
            self.assertEqual(len(root.findall(".//{*}rect")), 367)
            self.assertIn("13", list(root.getroot().itertext()))
            report = (Path(tmp) / "HEALTH.md").read_text()
            self.assertNotIn("nullbyte", report)
            self.assertIn("13 contributions", report)


if __name__ == "__main__":
    unittest.main()
