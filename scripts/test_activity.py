import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from activity import describe, render, validate_dates  # noqa: E402

NS = "{http://www.w3.org/2000/svg}"


def snapshot(counts, end="2026-12-13", ledger=()):
    return dict(counts=counts, end=end, public=7, ledger=list(ledger))


class ActivityTests(unittest.TestCase):
    def test_rejects_partial_calendar(self):
        with self.assertRaises(ValueError):
            render(snapshot([0]))

    def test_missing_or_repeated_dates(self):
        for date in ["2024-02-28", "2024-03-01"]:
            with self.subTest(date=date), self.assertRaises(ValueError):
                validate_dates([("2024-02-28", 1), (date, 2)])
        validate_dates([("2024-02-28", 1), ("2024-02-29", 0), ("2024-03-01", 2)])

    def test_rejects_invalid_counts(self):
        for value in [-1, True, "1"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                render(snapshot([0] * 364 + [value]))

    def test_one_star_per_active_day_and_real_totals(self):
        counts = [0] * 365 + [13]
        counts[100] = 2
        with tempfile.TemporaryDirectory() as tmp:
            render(snapshot(counts, "2024-12-31", [["2024-12-30", "nullbyte", "merged #1  A & B <ok>"]]), tmp)
            root = ElementTree.parse(Path(tmp) / "vii-chronicle.svg").getroot()
        stars = [c for c in root.iter(NS + "circle") if c.get("class") == "st"]
        self.assertEqual(len(stars), 2)
        words = " ".join(root.itertext())
        self.assertIn("15", words)          # total contributions
        self.assertIn("A & B <ok>", words)  # escaped, still readable
        self.assertIn("15 contributions", root.find(NS + "desc").text)

    def test_empty_ledger_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            render(snapshot([0] * 365), out_dir=tmp)
            words = " ".join(ElementTree.parse(Path(tmp) / "vii-chronicle.svg").getroot().itertext())
        self.assertIn("No public events", words)

    def test_describe_ignores_unknown_and_foreign_detail(self):
        none = lambda *_: ""  # noqa: E731
        self.assertIsNone(describe({"type": "WatchEvent", "payload": {}}, none))
        self.assertEqual(describe({"type": "PushEvent", "payload": {"ref": "refs/heads/main"}}, none), "pushed to main")
        pr = {"type": "PullRequestEvent", "repo": {"name": "Sunless-LFL/x"},
              "payload": {"action": "closed", "pull_request": {"number": 3, "merged": True}}}
        self.assertEqual(describe(pr, lambda r, n: "Title"), "merged #3  Title")


if __name__ == "__main__":
    unittest.main()
