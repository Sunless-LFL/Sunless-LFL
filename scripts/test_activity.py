import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from activity import render


class ActivityTests(unittest.TestCase):
    def test_rejects_partial_calendar(self):
        with self.assertRaises(ValueError):
            render(dict(counts=[0], end="2026-12-13"))

    def test_leap_year_and_partial_weeks(self):
        snapshot = dict(counts=[0] * 365 + [13], end="2024-12-31", projects=1,
                        stars=0, repos={})
        with tempfile.TemporaryDirectory() as tmp:
            with patch("activity.Path", side_effect=lambda name: Path(tmp) / name):
                render(snapshot)
            root = ElementTree.parse(Path(tmp) / "assets/activity.svg")
            self.assertEqual(len(root.findall(".//{*}rect")), 367)
            self.assertIn("13", list(root.getroot().itertext()))
            self.assertNotIn("nullbyte", (Path(tmp) / "HEALTH.md").read_text())


if __name__ == "__main__":
    unittest.main()
