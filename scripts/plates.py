"""Draw the static SUNLESS plates (I, II, III and the closing plate) as SVG.

    python scripts/plates.py

Deterministic: the same inputs give byte-identical files, which CI checks.
Plate II reads data/nullbyte.json (real output of Nullbyte's sample run, see
scripts/extract_nullbyte.py). Plate III encodes the rule lists from the Win32
Process Monitor source. Nothing here is decorative data.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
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
    raise ValueError(ch)


def wordmark(x0, y0, h, w, gap, t, word="SUNLESS"):
    prims = []
    for i, ch in enumerate(word):
        prims += _letter(ch, x0 + i * (w + gap), y0, w, h, t)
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


def figure(x, y, value, label):
    return (text(x, y, value, 40, "w n", anchor="end")
            + text(x, y + 22, label.upper(), 11, "g", 2, "end"))


def save(name, w, h, title, desc, body, out=None):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
           f'aria-labelledby="t d"><title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>'
           f'<style>{CSS}</style><rect width="{w}" height="{h}" fill="#000"/>{body}</svg>\n')
    ElementTree.fromstring(svg)
    folder = Path(out) if out else OUT
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(svg, encoding="utf-8", newline="\n")


def fade(gid, x0, x1, peak=1.0):
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x0}" x2="{x1}">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".14" stop-color="#fff" stop-opacity="{peak}"/>'
            f'<stop offset=".86" stop-color="#fff" stop-opacity="{peak}"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')


# ---------------------------------------------------------------- plate I

def plate_field():
    W, H = 1280, 460
    letter_w, gap, cap, t = 84, 50, 124, 13
    total = 7 * letter_w + 6 * gap
    x0, y0 = (W - total) / 2, 160
    prims = wordmark(x0, y0, cap, letter_w, gap, t)
    clear = t / 2 + 2.2
    lines = []
    lx0, lx1 = 64, W - 64
    y = 96.0
    while y <= 348:
        segs, start, step = [], None, 0.5
        x = lx0
        while x <= lx1:
            inside = (x0 - 10 <= x <= x0 + total + 10 and y0 - 10 <= y <= y0 + cap + 10
                      and min(_dist(x, y, p) for p in prims) <= clear)
            if not inside and start is None:
                start = x
            if inside and start is not None:
                segs.append((start, x - step))
                start = None
            x += step
        if start is not None:
            segs.append((start, lx1))
        weight = 0.22 + 0.62 * math.exp(-((y - (y0 + cap / 2)) / 92) ** 2)
        d = "".join(f"M{a:.1f} {y:.1f}H{b:.1f}" for a, b in segs if b - a > 0.4)
        lines.append((d, weight))
        y += 4
    dim = "".join(f'<path d="{d}" stroke-opacity="{o:.2f}"/>' for d, o in lines)
    ruler = "".join(f"M{40 - (6 if i % 5 == 0 else 3)} {96 + 4 * i}H40" for i in range(len(lines)))
    lit = "".join(f'<path d="{d}"/>' for d, _ in lines)
    defs = (f'<defs>{fade("fx", lx0, lx1)}'
            '<linearGradient id="beam"><stop offset="0" stop-color="#000"/>'
            '<stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            '<mask id="scan" maskUnits="userSpaceOnUse" x="0" y="0" width="1280" height="460">'
            '<rect class="beam" x="-260" y="0" width="260" height="460" fill="url(#beam)"/></mask>'
            '<mask id="edges" maskUnits="userSpaceOnUse" x="0" y="0" width="1280" height="460">'
            f'<rect x="0" y="0" width="1280" height="460" fill="url(#fx)"/></mask></defs>')
    anim = ('<style>.beam{animation:beam 15s cubic-bezier(.4,0,.6,1) infinite}'
            '@keyframes beam{0%,8%{transform:translateX(0)}72%,100%{transform:translateX(1800px)}}'
            '.cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}</style>')
    body = (defs + anim + crops(W, H)
            + text(64, 58, "SUNLESS-LFL", 12, "w", 3)
            + text(W - 64, 58, "SECURITY TOOLING  /  SYSTEMS", 12, "g", 3, "end")
            + f'<g mask="url(#edges)" fill="none" stroke-width="1">'
            + f'<g stroke="{SILVER}">{dim}</g>'
            + f'<g stroke="{WHITE}" stroke-width="1.15" mask="url(#scan)">{lit}</g></g>'
            + f'<path d="{ruler}M40 96V{96 + 4 * (len(lines) - 1)}" stroke="{GREY}" stroke-width=".8"/>'
            + text(64, 404, "Observe. Understand. Detect.", 14, "", 1.5)
            + f'<rect class="cur" x="352" y="393" width="8" height="13" fill="{WHITE}"/>')
    save("i-field.svg", W, H, "SUNLESS",
         "The word SUNLESS appears only as gaps in a field of fine horizontal lines. "
         "A soft band of light sweeps across the field. Observe. Understand. Detect.", body)


# ---------------------------------------------------------------- plate II

def plate_nullbyte():
    data = json.loads((ROOT / "data" / "nullbyte.json").read_text(encoding="utf-8"))
    W, H = 1280, 600

    def ts(s):
        return datetime.fromisoformat(s).replace(tzinfo=None)

    times = sorted({ts(e[1]) for e in data["entries"]} | {ts(f[2]) for f in data["findings"]})
    t0, t1 = times[0], times[-1]
    ax0, ax1 = 240, 1216
    # Idle stretches longer than IDLE seconds are drawn as a short marked break,
    # so the busy minutes get the width. Breaks are labelled with their length.
    IDLE, BREAK = 300, 40
    knots, breaks, acc = [(times[0], 0.0)], [], 0.0
    for a, b in zip(times, times[1:]):
        gap = (b - a).total_seconds()
        acc += BREAK if gap > IDLE else gap
        if gap > IDLE:
            breaks.append((a, b))
        knots.append((b, acc))
    lookup = {t: v for t, v in knots}
    span = acc

    def X(s):
        return ax0 + lookup[ts(s)] / span * (ax1 - ax0)

    files = data["files"]
    band_h, band_gap, top = 34, 16, 200
    out = []
    for i, name in enumerate(files):
        by = top + i * (band_h + band_gap)
        mine = [e for e in data["entries"] if e[0] == name]
        out.append(text(64, by + band_h / 2 + 4, name, 12) + text(206, by + band_h / 2 + 4, str(len(mine)), 12, "g", anchor="end"))
        out.append(f'<path d="M{ax0} {by + band_h}H{ax1}" stroke="{CHAR}"/>')
        out.append('<path d="' + "".join(f"M{X(e[1]):.1f} {by + 4}V{by + band_h}" for e in mine)
                   + f'" stroke="{SILVER}" stroke-opacity=".55"/>')
    fy = top + len(files) * (band_h + band_gap) + 8
    sev = {"CRITICAL": 46, "HIGH": 30, "MEDIUM": 18, "LOW": 10}
    out.append(text(64, fy + 26, "findings", 12, "w") + text(206, fy + 26, str(len(data["findings"])), 12, "w", anchor="end"))
    out.append('<path d="' + "".join(f"M{X(f[2]):.1f} {top}V{fy}" for f in data["findings"])
               + f'" stroke="{WHITE}" stroke-opacity=".10"/>')
    out.append('<path d="' + "".join(f"M{X(f[2]):.1f} {fy}v{sev[f[1]]}" for f in data["findings"])
               + f'" stroke="{WHITE}" stroke-width="1.4"/>')
    axis_y = fy + 66
    axis = [f"M{ax0} {axis_y}H{ax1}"]
    out.append(text(ax0, axis_y + 24, t0.strftime("%H:%M:%S"), 11, "g")
               + text(ax1, axis_y + 24, t1.strftime("%H:%M:%S"), 11, "g", anchor="end"))
    for a_, b_ in breaks:
        xa = X(a_.isoformat()) + BREAK / span * (ax1 - ax0) / 2
        minutes = round((b_ - a_).total_seconds() / 60)
        out.append(f'<path d="M{xa - 6:.1f} {axis_y + 5}l5 -10M{xa:.1f} {axis_y + 5}l5 -10" stroke="{SILVER}"/>'
                   f'<rect x="{xa - 4:.1f}" y="{axis_y - 1}" width="6" height="2" fill="#000"/>'
                   + text(xa, axis_y - 12, f"{minutes} min idle", 11, "g", anchor="middle"))
    out.append(f'<path d="{"".join(axis)}" stroke="{GREY}"/>')
    counts = {}
    for f in data["findings"]:
        counts[f[1]] = counts.get(f[1], 0) + 1
    legend = "   ".join(f"{k.lower()} {counts[k]}" for k in ("CRITICAL", "HIGH", "MEDIUM") if k in counts)
    anim = ('<style>.ph{animation:ph 20s linear infinite}'
            f'@keyframes ph{{0%{{transform:translateX(0);opacity:0}}5%{{opacity:.7}}90%{{opacity:.7}}100%{{transform:translateX({ax1 - ax0}px);opacity:0}}}}</style>')
    body = (anim + crops(W, H)
            + text(64, 72, "II", 12, "g", 3) + text(100, 72, "NULLBYTE", 22, "w", 7)
            + text(100, 102, "Security log analysis  ·  Python CLI", 13)
            + figure(860, 82, str(len(data["entries"])), "log entries")
            + figure(1030, 82, str(len(data["findings"])), "findings")
            + figure(1216, 82, str(data["tests"]), "tests")
            + "".join(out)
            + f'<path class="ph" d="M{ax0} {top - 10}V{fy + 52}" stroke="{WHITE}" stroke-width="1"/>'
            + text(64, H - 40, "sample_logs/  ·  synthetic  ·  RFC 5737 addresses  ·  no network calls", 11, "g", 1)
            + text(W - 64, H - 40, legend, 11, "g", 1, "end"))
    save("ii-nullbyte.svg", W, H, "Nullbyte: one real analysis run",
         f"Timeline of the {len(data['entries'])} entries in Nullbyte's four synthetic sample logs, "
         f"one track per file, with the {len(data['findings'])} findings below ({legend}). "
         f"{data['tests']} automated tests.", body)


# ---------------------------------------------------------------- plate III

READERS = ["AcroRd32.exe", "Acrobat.exe", "SumatraPDF.exe", "FoxitPDFReader.exe",
           "FoxitReader.exe", "msedge.exe", "chrome.exe"]
CHILDREN = ["cmd.exe", "powershell.exe", "pwsh.exe", "wscript.exe", "cscript.exe",
            "mshta.exe", "rundll32.exe", "regsvr32.exe"]
DEMO = ("SumatraPDF.exe", "cmd.exe")
RULE_CHECKS = 9  # Check(...) calls in test_rules.cpp


def plate_win32():
    W, H = 1280, 600
    lx, rx = 400, 880
    py = {n: 206 + i * 52 for i, n in enumerate(READERS)}
    cy = {n: 188 + i * 48 for i, n in enumerate(CHILDREN)}
    edges, hot = [], ""
    for p, y1 in py.items():
        for c, y2 in cy.items():
            d = f"M{lx} {y1}C{(lx + rx) / 2} {y1} {(lx + rx) / 2} {y2} {rx} {y2}"
            if (p, c) == DEMO:
                hot = d
            else:
                edges.append(d)
    labels = "".join(text(lx - 18, y + 4, n, 13, "w" if n == DEMO[0] else "", anchor="end") for n, y in py.items())
    labels += "".join(text(rx + 18, y + 4, n, 13, "w" if n == DEMO[1] else "") for n, y in cy.items())
    nodes = "".join(f'<path d="M{lx - 3} {y}h6" stroke="{WHITE}"/>' for y in py.values())
    nodes += "".join(f'<path d="M{rx - 3} {y}h6" stroke="{WHITE}"/>' for y in cy.values())
    anim = ('<style>.pulse{stroke-dasharray:60 1000;animation:pulse 6s cubic-bezier(.5,0,.5,1) infinite}'
            '@keyframes pulse{0%{stroke-dashoffset:60;opacity:0}10%{opacity:1}70%{stroke-dashoffset:-1000;opacity:1}71%,100%{opacity:0}}</style>')
    n = len(READERS) * len(CHILDREN)
    body = (anim + crops(W, H)
            + text(64, 72, "III", 12, "g", 3) + text(110, 72, "WIN32 PROCESS MONITOR", 22, "w", 7)
            + text(110, 102, "Process telemetry  ·  C++17  ·  Win32 API", 13)
            + figure(860, 82, str(n), "watched pairs")
            + figure(1030, 82, "2 s", "snapshot interval")
            + figure(1216, 82, str(RULE_CHECKS), "rule checks")
            + text(lx - 18, 160, "PARENT", 11, "g", 3, "end") + text(rx + 18, 160, "CHILD", 11, "g", 3)
            + f'<path d="{"".join(edges)}" fill="none" stroke="{SILVER}" stroke-opacity=".28"/>'
            + f'<path d="{hot}" fill="none" stroke="{WHITE}" stroke-width="1.4"/>'
            + f'<path class="pulse" d="{hot}" pathLength="1000" fill="none" stroke="#fff" stroke-width="3"/>'
            + nodes + labels
            + text(64, H - 40, "Rule 01  ·  a document reader starting a shell or script host raises [ALERT][HIGH]", 11, "g", 1)
            + text(W - 64, H - 40, "white: the pair CI reproduces with a harmless helper", 11, "g", 1, "end"))
    save("iii-win32.svg", W, H, "Win32 Process Monitor: rule 01",
         f"Every parent and child pair watched by rule 01: {len(READERS)} document readers and "
         f"{len(CHILDREN)} shells or script hosts, {n} pairs. SumatraPDF.exe to cmd.exe is highlighted: "
         "CI starts that pair with a harmless helper and requires the alert.", body)


# ---------------------------------------------------------------- closing

def plate_close():
    W, H = 1280, 300
    cy, xs, xe = 138, 64, 1000
    n = 25

    def smooth(x, a, b):
        k = max(0.0, min(1.0, (x - a) / (b - a)))
        return k * k * (3 - 2 * k)

    paths = []
    for i in range(n):
        y0 = cy + (i - (n - 1) / 2) * 7.2
        amp = 2.2 + 3.2 * ((i * 7) % 5) / 4
        k = 0.010 + 0.004 * ((i * 3) % 7) / 6
        ph = i * 0.9
        pts = []
        for x in range(xs, xe + 1, 4):
            s = smooth(x, 180, 900)
            y = cy + (y0 - cy) * (1 - s) + amp * math.sin(k * x + ph) * (1 - s)
            pts.append(f"{x} {y:.2f}")
        paths.append("M" + "L".join(pts))
    field = "".join(f'<path d="{d}"/>' for d in paths)
    pulses = "".join(f'<path class="p" style="animation-delay:{(i * 0.43) % 9:.2f}s" d="{d}" pathLength="1000"/>'
                     for i, d in enumerate(paths) if i % 3 == 0)
    mark_h, mark_w, mark_gap = 16, 11, 7
    mx = xe + 26
    mark = stroke_path(wordmark(mx, cy - mark_h / 2, mark_h, mark_w, mark_gap, 1.6))
    anim = ('<style>.p{fill:none;stroke:#fff;stroke-width:1.6;stroke-dasharray:22 1000;'
            'animation:p 9s cubic-bezier(.3,0,.7,1) infinite both}'
            '@keyframes p{0%{stroke-dashoffset:22;opacity:0}8%{opacity:1}88%{opacity:1}100%{stroke-dashoffset:-1000;opacity:0}}</style>')
    body = (anim + f'<defs>{fade("cf", xs, xe + 400, .9)}</defs>' + crops(W, H)
            + f'<g fill="none" stroke="url(#cf)" stroke-width=".8" stroke-opacity=".7">{field}</g>'
            + pulses
            + f'<path d="{mark}" fill="none" stroke="{WHITE}" stroke-width="1.6" stroke-linecap="round"/>'
            + text(W / 2, H - 46, "Nothing escapes the signal.", 13, "", 2, "middle"))
    save("vi-close.svg", W, H, "Nothing escapes the signal.",
         "Twenty-five faint, oscillating lines converge into a single line that ends in the word SUNLESS, "
         "drawn in thin strokes. Small pulses travel along the lines and merge.", body)


if __name__ == "__main__":
    plate_field()
    plate_nullbyte()
    plate_win32()
    plate_close()
    print("plates written to", OUT)
