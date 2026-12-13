"""Shared drawing helpers for the SUNLESS plates: letterforms, text, files.

The plates themselves are drawn by archive.py (static), activity.py and
chamber.py (refreshed by the Plates workflow).
"""
from __future__ import annotations

import math
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "plates"

WHITE, SILVER, GREY, CHAR = "#eef1f3", "#a4aaaf", "#62686d", "#2b2e31"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
SANS = "'Helvetica Neue',Helvetica,Arial,sans-serif"
CSS = f"""text{{font-family:{MONO};fill:{SILVER}}}
.w{{fill:{WHITE}}}.g{{fill:{GREY}}}.n{{font-family:{SANS};font-weight:300}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""


# ---------------------------------------------------------------- letterforms
# SUNLESS is drawn from centre lines (segments and arcs) with a fixed stroke.
# A point belongs to a letter when its distance to a centre line is <= stroke/2.

def _letter(ch: str, x0: float, y0: float, w: float, h: float, t: float):
    xl, xr, yt, yb = x0 + t / 2, x0 + w - t / 2, y0 + t / 2, y0 + h - t / 2
    ym = (yt + yb) / 2
    if ch == "S":
        r = (ym - yt) / 2
        return [("seg", xr, yt, xl + r, yt), ("arc", xl + r, yt + r, r, 90, 270),
                ("seg", xl + r, ym, xr - r, ym), ("arc", xr - r, ym + r, r, -90, 90),
                ("seg", xr - r, yb, xl, yb)]
    if ch == "U":
        r = (xr - xl) / 2
        return [("seg", xl, yt, xl, yb - r), ("arc", xl + r, yb - r, r, 0, 180),
                ("seg", xr, yb - r, xr, yt)]
    if ch == "N":
        return [("seg", xl, yb, xl, yt), ("seg", xl, yt, xr, yb), ("seg", xr, yb, xr, yt)]
    if ch == "L":
        return [("seg", xl, yt, xl, yb), ("seg", xl, yb, xr, yb)]
    if ch == "E":
        return [("seg", xl, yt, xl, yb), ("seg", xl, yt, xr, yt),
                ("seg", xl, ym, xr - (xr - xl) * 0.18, ym), ("seg", xl, yb, xr, yb)]
    if ch == "I":
        xm = (xl + xr) / 2
        return [("seg", xm, yt, xm, yb)]
    if ch == "O":
        r = (xr - xl) / 2
        return [("arc", xl + r, yt + r, r, 180, 360), ("seg", xr, yt + r, xr, yb - r),
                ("arc", xl + r, yb - r, r, 0, 180), ("seg", xl, yb - r, xl, yt + r)]
    if ch == "D":
        r = (xr - xl) / 2
        return [("seg", xl, yt, xl, yb), ("seg", xl, yt, xr - r, yt), ("arc", xr - r, yt + r, r, -90, 0),
                ("seg", xr, yt + r, xr, yb - r), ("arc", xr - r, yb - r, r, 0, 90), ("seg", xr - r, yb, xl, yb)]
    raise ValueError(ch)


def advance(ch, w):
    return w * 0.25 if ch == "I" else w


def word_width(word, w, gap):
    return sum(advance(c, w) for c in word) + gap * (len(word) - 1)


def wordmark(x0, y0, h, w, gap, t, word="SUNLESS"):
    prims, x = [], x0
    for ch in word:
        prims += _letter(ch, x, y0, advance(ch, w), h, t)
        x += advance(ch, w) + gap
    return prims


def _dist(px, py, p):
    if p[0] == "seg":
        _, ax, ay, bx, by = p
        dx, dy = bx - ax, by - ay
        k = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px - ax - k * dx, py - ay - k * dy)
    # arc: angles in degrees, screen coordinates (y down), swept from a0 to a1
    _, cx, cy, r, a0, a1 = p
    ang = math.degrees(math.atan2(py - cy, px - cx))
    for a in (ang, ang + 360, ang - 360):
        if a0 <= a <= a1:
            return abs(math.hypot(px - cx, py - cy) - r)
    ends = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (a0, a1)]
    return min(math.hypot(px - ex, py - ey) for ex, ey in ends)


def stroke_path(prims):
    """SVG path data for the centre lines (used where the word is drawn, not cut)."""
    d = []
    for p in prims:
        if p[0] == "seg":
            d.append(f"M{p[1]:.2f} {p[2]:.2f}L{p[3]:.2f} {p[4]:.2f}")
        else:
            _, cx, cy, r, a0, a1 = p
            sx, sy = cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0))
            ex, ey = cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1))
            d.append(f"M{sx:.2f} {sy:.2f}A{r:.2f} {r:.2f} 0 {int(a1 - a0 > 180)} 1 {ex:.2f} {ey:.2f}")
    return "".join(d)


# ---------------------------------------------------------------- helpers

def crops(w, h, m=22, s=12):
    d = "".join(f"M{x} {y + sy}V{y}H{x + sx}" for x, y, sx, sy in
                [(m, m, s, s), (w - m, m, -s, s), (m, h - m, s, -s), (w - m, h - m, -s, -s)])
    return f'<path d="{d}" fill="none" stroke="{GREY}" stroke-width="1"/>'


def text(x, y, s, size=13, cls="", spacing=0, anchor="start", extra=""):
    c = f' class="{cls}"' if cls else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x}" y="{y}" font-size="{size}"{c}{ls}{a}{extra}>{escape(s)}</text>'


def figure(x, y, value, label, big=40, small=11):
    return (text(x, y, value, big, "w n", anchor="end")
            + text(x, y + small + 11, label.upper(), small, "g", 2, "end"))


def save(name, w, h, title, desc, body, out=None, mobile=False):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
           f'aria-labelledby="t d"><title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>'
           f'<style>{CSS}</style><rect width="{w}" height="{h}" fill="#000"/>{body}</svg>\n')
    ElementTree.fromstring(svg)
    folder = Path(out) if out else (OUT / "m" if mobile else OUT)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(svg, encoding="utf-8", newline="\n")


def fade(gid, x0, x1, peak=1.0):
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x0}" x2="{x1}">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".14" stop-color="#fff" stop-opacity="{peak}"/>'
            f'<stop offset=".86" stop-color="#fff" stop-opacity="{peak}"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')


def mono_width(s, size, spacing=0):
    """Generous estimate of monospace text width (0.62 em per character)."""
    return len(s) * (size * 0.62 + spacing)
