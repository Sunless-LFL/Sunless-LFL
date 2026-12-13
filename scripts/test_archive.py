import datetime as dt
import re
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chamber  # noqa: E402
import check_identity  # noqa: E402
from archive import atbash, generate, roman  # noqa: E402

NS = "{http://www.w3.org/2000/svg}"


def academic_hits(s):
    s = check_identity.APPROVED.sub(" ", s)
    return [p.pattern for p in check_identity.ACADEMIC if p.search(s)]


class IdentityGuard(unittest.TestCase):
    def test_approved_line_passes(self):
        self.assertEqual(academic_hits("SUNLESS  IV / COMPUTER ENGINEERING  Security"), [])
        self.assertEqual(academic_hits("iv / Computer Engineering"), [])

    def test_other_study_details_fail(self):
        for s in ["4th year", "fourth-year student", "Year 4", "4ème année", "2026-2027",
                  "III / Computer Engineering", "a computer engineering course", "internship"]:
            with self.subTest(s=s):
                self.assertTrue(academic_hits(s))

    def test_dates_and_numerals_elsewhere_pass(self):
        for s in ["14 Dec 2025 — 13 Dec 2026", "XII.MMXXVI", "PROJECT / III", "II  —  THE WATCHER"]:
            with self.subTest(s=s):
                self.assertEqual(academic_hits(s), [])


class Chamber(unittest.TestCase):
    def test_every_word_round_trips(self):
        for hexed in chamber.MASKED:
            word = chamber.unmask(hexed)
            self.assertRegex(word, r"^[a-z]{4,8}$")
            self.assertEqual(chamber.solve(chamber.hands(word)), word)

    def test_stable_within_a_week_and_changes_across(self):
        monday = dt.date(2026, 12, 14)
        same = {chamber.word_for(monday + dt.timedelta(days=d))[0] for d in range(7)}
        self.assertEqual(len(same), 1)
        self.assertNotEqual(chamber.word_for(monday)[0], chamber.word_for(monday + dt.timedelta(days=7))[0])

    def test_plate_never_prints_the_answer(self):
        day = dt.date(2026, 12, 13)
        with tempfile.TemporaryDirectory() as tmp:
            word = chamber.render(day, out=tmp)
            svg = (Path(tmp) / "viii-chamber.svg").read_text(encoding="utf-8")
        self.assertNotIn(word, svg.lower())
        self.assertIn(chamber.hashlib.sha256(word.encode()).hexdigest()[:4], svg)
        ElementTree.fromstring(svg)


class Facts(unittest.TestCase):
    def test_enumeration_matches_main_cpp(self):
        self.assertEqual(generate(0), "a")
        self.assertEqual(generate(25), "z")
        self.assertEqual(generate(26), "aa")
        self.assertEqual(generate(9826804), "umbra")

    def test_helpers(self):
        self.assertEqual(roman(2026), "MMXXVI")
        self.assertEqual(atbash(atbash("THERE IS ORDER")), "THERE IS ORDER")

    def test_readme_links_every_plate_and_has_no_prose(self):
        root = Path(__file__).resolve().parent.parent
        readme = (root / "README.md").read_text(encoding="utf-8")
        for src in re.findall(r'src="(plates/[^"]+)"', readme) + re.findall(r'srcset="(plates/[^"]+)"', readme):
            self.assertTrue((root / src).exists(), src)
        visible = re.sub(r"<[^>]+>", "", readme).strip()
        self.assertEqual(visible, "")


if __name__ == "__main__":
    unittest.main()
