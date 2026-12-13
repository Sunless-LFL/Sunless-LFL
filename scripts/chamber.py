"""VI, the chamber: a small puzzle that changes every ISO week.

    python scripts/chamber.py [YYYY-MM-DD]

One dial per letter of a hidden word. Read each hand on the letter wheel of
plate III (a at the top, clockwise, 26 marks), then turn it back by the dial's
numeral: dial i has advanced i marks. The plate prints the first 8 hex digits
of sha256(answer) so a solver can check without the answer being shown.

The words are stored masked so that a casual glance at this file does not
spoil the week; anyone determined can of course run it.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from archive import P, roman, seal, style  # noqa: E402
from plates import CHAR, GREY, SILVER, WHITE, crops, save, text  # noqa: E402

KEY = hashlib.sha256(b"there is order in the unseen").digest()
MASKED = [
    "d44e9c3dfa", "d7468d3ffea5", "c4409226eba499", "cf4c9d3beea5929d",
    "ce418d26ffbe9d96", "d24c923cefbe9f9d", "d146903af6b58e99", "cc468c26ffbe9d96",
    "cd42903bfea592", "d246903bf2b99994", "c94c8c26e1b892", "d056972aef",
]


def mask(word: str) -> str:
    return bytes(ord(c) ^ KEY[i] for i, c in enumerate(word)).hex()


def unmask(hexed: str) -> str:
    return "".join(chr(b ^ KEY[i]) for i, b in enumerate(bytes.fromhex(hexed)))


def word_for(day: dt.date) -> tuple[str, int, int]:
    year, week, _ = day.isocalendar()
    return unmask(MASKED[(year * 53 + week) % len(MASKED)]), week, year


def hands(word: str) -> list[int]:
    """Mark (0 = a, at the top) each hand points to: letter + its numeral."""
    return [(ord(c) - 97 + i + 1) % 26 for i, c in enumerate(word.lower())]


def solve(marks: list[int]) -> str:
    return "".join(chr(97 + (m - i - 1) % 26) for i, m in enumerate(marks))


def dial(cx, cy, r, mark, numeral, size):
    ticks = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, r, -90 + k * 360 / 26),
                                                          *P(cx, cy, r - (r * .2 if k == 0 else r * .1), -90 + k * 360 / 26))
                    for k in range(26))
    a = -90 + mark * 360 / 26
    hx, hy = P(cx, cy, r * .78, a)
    tx, ty = P(cx, cy, -r * .18, a)
    return (f'<circle cx="{cx}" cy="{cy}" r="{r + 6:.1f}" fill="none" stroke="{CHAR}"/>'
            f'<path d="{ticks}" stroke="{SILVER}" stroke-width=".9"/>'
            f'<path d="M{tx:.1f} {ty:.1f}L{hx:.1f} {hy:.1f}" stroke="{WHITE}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<circle cx="{cx}" cy="{cy}" r="2.4" fill="{WHITE}"/>'
            + text(cx, cy + r + size * 2.1, numeral, size, "g", 2, "middle"))


def render(day: dt.date, mobile=False, out=None):
    word, week, year = word_for(day)
    marks = hands(word)
    assert solve(marks) == word.lower()
    digest = hashlib.sha256(word.lower().encode()).hexdigest()[:8]
    n = len(marks)
    if mobile:
        W, H, M = 720, 1000, 48
        per_row = 4
        rows = math.ceil(n / per_row)
        r, gap_x, y0, gap_y, num = 56, 156, 560, 200, 18
        H = y0 + (rows - 1) * gap_y + 200
        head = (text(M, 96, "VI  —  THE CHAMBER", 20, "g", 5)
                + text(M, 152, "AN OPEN QUESTION", 38, "w", 7)
                + text(M, 228, "Read each hand on the wheel", 22, "", 1)
                + text(M, 264, "of the Cipher. Every hand has", 22, "", 1)
                + text(M, 300, "turned as many marks as its", 22, "", 1)
                + text(M, 336, "numeral.", 22, "", 1)
                + text(M, 400, f"sha256(answer)  {digest[:4]} {digest[4:]}…", 20, "w", 1)
                + text(M, 436, f"cycle {roman(week)} · a new question each Monday", 17, "g", 1))
        body = ""
        for i, m in enumerate(marks):
            row, col = divmod(i, per_row)
            in_row = min(per_row, n - row * per_row)
            x = W / 2 + (col - (in_row - 1) / 2) * gap_x
            body += dial(round(x, 1), y0 + row * gap_y, r, m, roman(i + 1).lower(), num)
    else:
        W, H, M = 1280, 560, 64
        r, gap_x, y = 48, 136, 400
        head = (text(M, 128, "VI  —  THE CHAMBER", 13, "g", 5)
                + text(M, 172, "AN OPEN QUESTION", 30, "w", 9)
                + text(760, 128, "Read each hand on the wheel of the Cipher.", 14, "", 1)
                + text(760, 154, "Every hand has turned as many marks as its numeral.", 14, "", 1)
                + text(760, 200, f"sha256(answer)  {digest[:4]} {digest[4:]}…", 13, "w", 1)
                + text(760, 226, f"cycle {roman(week)} · a new question each Monday", 11, "g", 1))
        body = "".join(dial(round(W / 2 + (i - (n - 1) / 2) * gap_x, 1), y, r, m, roman(i + 1).lower(), 12)
                       for i, m in enumerate(marks))
    sl, scss = seal(W - M - 40 if mobile else W / 2, 120 if mobile else 286, 28, "q",
                    animate=True, inscription=False, horizon=1.6, weight=.8)
    glint = ('<defs><linearGradient id="gl"><stop offset="0" stop-color="#000"/><stop offset=".5" stop-color="#fff"/>'
             f'<stop offset="1" stop-color="#000"/></linearGradient><mask id="gm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
             f'<rect width="{W}" height="{H}" fill="#fff" fill-opacity=".72"/><rect class="gx" x="-240" width="240" height="{H}" fill="url(#gl)"/></mask></defs>')
    css = scss + f'.gx{{animation:gx 11s ease-in-out infinite}}@keyframes gx{{0%,20%{{transform:translateX(0)}}80%,100%{{transform:translateX({W + 480}px)}}}}'
    save("viii-chamber.svg", W, H, "VI, The Chamber: an open question",
         f"A puzzle that changes weekly. {n} dials, each with one hand. Read each hand on the letter wheel of "
         "plate III (a at the top, clockwise), then turn it back by the dial's numeral. "
         f"The first eight hex digits of sha256 of the answer are {digest}.",
         glint + style(css) + crops(W, H) + head + sl + f'<g mask="url(#gm)">{body}</g>', out=out, mobile=mobile)
    return word


if __name__ == "__main__":
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.datetime.now(dt.timezone.utc).date()
    render(day)
    render(day, mobile=True)
    print(f"chamber written for ISO week {day.isocalendar()[1]}")
