"""Fail if the public profile names its author or reveals personal details.

Scans README.md, plates/ and data/. Forbidden words are stored only as salted
SHA-256 prefixes, so this file does not republish them. Any e-mail address
fails as well, and so does any statement of study year or academic period,
except the one approved line: "IV / Computer Engineering".
Run: python scripts/check_identity.py
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = {
    "b258d755e89f6699d53d",
    "603cda1ee25810dac0b5",
    "0e7fde70f58079c26e24",
    "d3b5fc9ec7109c88368e",
    "6d07ffa02019313c8e39",
    "8a88755b582f5d1c3f2e",
    "21a980d6e863d3cf240c",
    "a1be9fbae9a7dbb8a82f",
    "3a88b70371a244cc5adf",
    "50b83fc80c17becfb50a",
    "ca433aabad008d09ca72",
    "c422cc0e64d749bbe6b5",
    "aa97d772984998a5acbb",
}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# The single approved study reference. Matched case-insensitively and removed
# before the academic checks run, so it is allowed exactly in this form.
APPROVED = re.compile(r"\bIV\s*/\s*Computer\s+Engineering\b", re.I)
ACADEMIC = [
    re.compile(r"\b(?:[1-6](?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|final)[\s-]*(?:year|yr)\b", re.I),
    re.compile(r"\b(?:year|yr|semester|level)\s*[1-6]\b", re.I),
    re.compile(r"\b[1-6]\s*(?:e|è|ème|eme)\s*ann[ée]e\b", re.I),
    re.compile(r"\b(?:I|II|III|IV|V|VI)\s*/\s*\w+\s+(?:engineering|science|studies)\b", re.I),
    re.compile(r"\b(?:computer|software|electrical)\s+engineering\b", re.I),
    re.compile(r"\b(?:student|undergraduate|internship|intern|promo(?:tion)?\s+20\d\d)\b", re.I),
    re.compile(r"\b20\d\d\s*[-–/]\s*20\d\d\b"),
]


def problems():
    files = [ROOT / "README.md", *sorted((ROOT / "plates").rglob("*.svg")), *sorted((ROOT / "data").glob("*.json"))]
    for path in files:
        content = path.read_text(encoding="utf-8")
        for pattern in ACADEMIC:
            if pattern.search(APPROVED.sub(" ", content)):
                yield f"{path.relative_to(ROOT)}: study period or year ({pattern.pattern[:24]}…)"
        for match in EMAIL.findall(content):
            if not match.endswith(("w3.org", "users.noreply.github.com")):
                yield f"{path.relative_to(ROOT)}: e-mail address"
        for word in set(re.findall(r"[a-z0-9]+", content.lower())):
            if hashlib.sha256(("sunless:" + word).encode()).hexdigest()[:20] in FORBIDDEN:
                yield f"{path.relative_to(ROOT)}: personal detail ({word[0]}…)"


if __name__ == "__main__":
    found = sorted(set(problems()))
    print("\n".join(found) or "identity check passed")
    sys.exit(1 if found else 0)
