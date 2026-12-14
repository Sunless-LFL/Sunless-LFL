"""THE BLACK ARCHIVE: draw the static SUNLESS plates.

    python scripts/archive.py

Every plate has a desktop layout (1280 wide, plates/) and a phone layout
(720 wide, plates/m/). Output is deterministic; CI regenerates and compares.

Facts come from the projects themselves:
  Nullbyte          data/nullbyte.json (its own parsers and detectors on sample_logs/)
  Win32 monitor     rule lists and check count from RuleEngine.cpp / test_rules.cpp
  Password tool     charset, length limit and enumeration from main.cpp
Plate V (chronicle) and VI (chamber) are dynamic: scripts/activity.py, scripts/chamber.py.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plates import (CHAR, GREY, SILVER, WHITE, _dist, crops, fade,  # noqa: E402
                    figure, save, stroke_path, text, word_width, wordmark)

ROOT = Path(__file__).resolve().parent.parent
MOTTO = "THERE IS ORDER IN THE UNSEEN"


def atbash(s: str) -> str:
    return "".join(chr(155 - ord(c)) if "A" <= c <= "Z" else c for c in s)


def roman(n: int) -> str:
    out = ""
    for v, r in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
                 (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + r, n - v
    return out


def P(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


# ---------------------------------------------------------------- the seal
# A circle that is never drawn: 48 chords tangent to it imply it. A horizon
# cuts the seal; below it everything is dimmer (the sun beneath the line).
# 26 graduations, one per letter, double as the cipher wheel of plate VI.
# The inscription ring reads THERE IS ORDER IN THE UNSEEN in Atbash.

def seal(cx, cy, R, uid, animate=True, inscription=True, horizon=1.42, weight=1.0):
    r_in, r_ch = R * 0.40, R * 0.66
    alpha = math.degrees(math.acos(r_in / r_ch))
    chords = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, r_ch, a - alpha), *P(cx, cy, r_ch, a + alpha))
                     for a in [i * 7.5 for i in range(48)])
    ticks = []
    for i in range(130):
        a = -90 + i * 360 / 130
        major = i % 5 == 0
        ticks.append("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, R, a), *P(cx, cy, R - (R * .07 if major else R * .03), a)))
    up, dn = f"su{uid}", f"sd{uid}"
    w = weight
    parts = [f'<clipPath id="{up}"><rect x="{cx - R * 2}" y="{cy - R * 2}" width="{R * 4}" height="{R * 2}"/></clipPath>'
             f'<clipPath id="{dn}"><rect x="{cx - R * 2}" y="{cy}" width="{R * 4}" height="{R * 2}"/></clipPath>']
    rot = f' class="rot{uid}"' if animate else ""
    rev = f' class="rev{uid}"' if animate else ""
    env = f'<g{rot}><path d="{chords}" fill="none" stroke="{SILVER}" stroke-width="{.7 * w}"/></g>'
    parts.append(f'<g clip-path="url(#{up})" opacity=".95">{env}</g>')
    parts.append(f'<g clip-path="url(#{dn})" opacity=".32">{env}</g>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r_ch:.1f}" fill="none" stroke="{GREY}" stroke-width="{.6 * w}"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{SILVER}" stroke-width="{.8 * w}" stroke-opacity=".8"/>')
    parts.append(f'<path d="{"".join(ticks)}" stroke="{SILVER}" stroke-width="{.7 * w}" stroke-opacity=".7"/>')
    if inscription and R >= 90:
        ri = R * 0.83
        parts.append(f'<path id="ins{uid}" d="M{cx - ri} {cy}A{ri} {ri} 0 1 1 {cx + ri} {cy}A{ri} {ri} 0 1 1 {cx - ri} {cy}" fill="none"/>')
        fs = max(7, R * 0.062)
        parts.append(f'<g{rev}><text font-size="{fs:.1f}" letter-spacing="{fs * .9:.1f}" fill="{GREY}">'
                     f'<textPath href="#ins{uid}">{atbash(MOTTO)}  ·  {atbash(MOTTO)}  ·</textPath></text></g>')
    hx = R * horizon
    marks = "".join(f"M{cx - hx + 10 + i * 7:.1f} {cy - 3}v6" for i in range(7))
    parts.append(f'<path d="M{cx - hx} {cy}H{cx + hx}{marks}" stroke="{WHITE}" stroke-width="{.9 * w}"/>')
    css = ""
    if animate:
        css = (f'.rot{uid}{{transform-origin:{cx}px {cy}px;animation:sr 120s linear infinite}}'
               f'.rev{uid}{{transform-origin:{cx}px {cy}px;animation:sr 240s linear infinite reverse}}')
    return "".join(parts), css


SEAL_KEYFRAMES = "@keyframes sr{to{transform:rotate(360deg)}}"


def sky(W, H, keep_out, seed=26, n=90):
    """A sparse field of fixed stars. The same seed gives the same sky in the
    opening and the closing plate; a few of them breathe."""
    rng = random.Random(seed)
    out = []
    for k in range(n):
        x, y = rng.uniform(30, W - 30), rng.uniform(30, H - 30)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in keep_out):
            continue
        r = rng.choice([.5, .5, .7, .9, 1.2])
        cls = ' class="br"' if k % 9 == 0 else ""
        out.append(f'<circle{cls} cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{WHITE}" fill-opacity="{rng.uniform(.25, .8):.2f}" '
                   f'style="animation-delay:{-k * .7 % 8:.1f}s"/>')
    return ("".join(out), ".br{animation:br 8s ease-in-out infinite}@keyframes br{50%{opacity:.15}}")


def style(css):
    return f"<style>{SEAL_KEYFRAMES}{css}</style>"


def header(x, y, numeral, title, name, sub, mobile, anchor="start"):
    """Section numeral, section title, project name and one line of context."""
    if mobile:
        return (text(x, y, f"{numeral}  —  {title}", 20, "g", 5, anchor)
                + text(x, y + 56, name, 40, "w", 8, anchor)
                + text(x, y + 96, sub, 22, "", 1, anchor))
    return (text(x, y, f"{numeral}  —  {title}", 13, "g", 5, anchor)
            + text(x, y + 44, name, 30, "w", 9, anchor)
            + text(x, y + 76, sub, 14, "", 1, anchor))


def lines_block(x, y, rows, size, gap, cls="", anchor="start"):
    return "".join(text(x, y + i * gap, r, size, cls, 1, anchor) for i, r in enumerate(rows))


# ---------------------------------------------------------------- opening

def field_lines(x0, y0, word, letter_w, gap, cap, t, lx0, lx1, ly0, ly1, step_y=4):
    total = word_width(word, letter_w, gap)
    prims = wordmark(x0, y0, cap, letter_w, gap, t, word)
    clear = t / 2 + 2.2
    out = []
    y = float(ly0)
    while y <= ly1:
        segs, start, x = [], None, lx0
        while x <= lx1:
            inside = (x0 - 10 <= x <= x0 + total + 10 and y0 - 10 <= y <= y0 + cap + 10
                      and min(_dist(x, y, p) for p in prims) <= clear)
            if not inside and start is None:
                start = x
            if inside and start is not None:
                segs.append((start, x - .5))
                start = None
            x += .5
        if start is not None:
            segs.append((start, lx1))
        weight = 0.2 + 0.7 * math.exp(-((y - (y0 + cap / 2)) / (cap * .75)) ** 2)
        out.append(("".join(f"M{a:.1f} {y:.1f}H{b:.1f}" for a, b in segs if b - a > .4), weight))
        y += step_y
    return out


def plate_opening(mobile=False):
    if mobile:
        W, H, M = 720, 1180, 48
        scx, scy, R = 360, 300, 190
        lw, gp, cap, t, fy0, ly0, ly1 = 54, 22, 92, 10, 640, 596, 780
        intro_y, s1, s2 = 870, 24, 26
    else:
        W, H, M = 1280, 860, 64
        scx, scy, R = 640, 250, 170
        lw, gp, cap, t, fy0, ly0, ly1 = 72, 44, 104, 12, 520, 480, 668
        intro_y, s1, s2 = 740, 14, 15
    total = word_width("SUNLESS", lw, gp)
    x0 = (W - total) / 2
    lines = field_lines(x0, fy0, "SUNLESS", lw, gp, cap, t, M + (0 if mobile else 40), W - M - (0 if mobile else 40), ly0, ly1)
    dim = "".join(f'<path d="{d}" stroke-opacity="{o:.2f}"/>' for d, o in lines)
    lit = "".join(f'<path d="{d}"/>' for d, _ in lines)
    sl, scss = seal(scx, scy, R, "o")
    # the thread from the seal's horizon down into the field
    thread_top, thread_bot = scy + R + 14, ly0 - 10
    defs = (f'<defs>{fade("fx", M + 40, W - M - 40)}'
            '<linearGradient id="beam"><stop offset="0" stop-color="#000"/>'
            '<stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="scan" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
            f'<rect class="beam" x="-300" y="0" width="300" height="{H}" fill="url(#beam)"/></mask>'
            f'<mask id="edges" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
            f'<rect width="{W}" height="{H}" fill="url(#fx)"/></mask>'
            '<radialGradient id="halo"><stop offset="0" stop-color="#fff" stop-opacity=".07"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>')
    css = (scss + '.beam{animation:beam 16s cubic-bezier(.4,0,.6,1) infinite}'
           f'@keyframes beam{{0%,10%{{transform:translateX(0)}}75%,100%{{transform:translateX({W + 600}px)}}}}'
           '.thr{stroke-dasharray:14 400;animation:thr 6s linear infinite}'
           '@keyframes thr{from{stroke-dashoffset:14}to{stroke-dashoffset:-400}}'
           '.halo{animation:halo 9s ease-in-out infinite}@keyframes halo{50%{opacity:.35}}')
    corner = 18 if mobile else 11
    hidden = ("" if mobile else
              text(W - M, H - 34, "XXVI · VII · " + atbash("UNSEEN"), 10, "g", 3, "end"))
    stars, st_css = sky(W, H, [(scx - R * 1.5, scy - R * 1.1, scx + R * 1.5, scy + R * 1.1),
                               (0, ly0 - 20, W, H)], seed=26)
    css += st_css
    body = (defs + style(css) + crops(W, H) + stars
            + text(M, 60 if not mobile else 70, "SUNLESS-LFL", corner, "w", 4)
            + text(W - M, 60 if not mobile else 70, "ARCHIVE · " + roman(2026), corner, "g", 4, "end")
            + f'<circle class="halo" cx="{scx}" cy="{scy}" r="{R * 1.6}" fill="url(#halo)"/>'
            + sl
            + f'<path d="M{scx} {thread_top}V{thread_bot}" stroke="{GREY}" stroke-width=".8"/>'
            + f'<path class="thr" d="M{scx} {thread_top}V{thread_bot}" stroke="{WHITE}" stroke-width="1.2"/>'
            + f'<g mask="url(#edges)" fill="none" stroke-width="1"><g stroke="{SILVER}">{dim}</g>'
            + f'<g stroke="{WHITE}" stroke-width="1.15" mask="url(#scan)">{lit}</g></g>'
            + text(W / 2, intro_y, "IV / COMPUTER ENGINEERING", s1, "g", 6, "middle")
            + text(W / 2, intro_y + s1 * 2.2, "SECURITY  ·  SYSTEMS  ·  DETECTION", s1, "w", 6, "middle")
            + f'<text x="{W / 2}" y="{intro_y + s1 * 5.4:.0f}" font-size="{s2 * 1.3:.0f}" class="n" text-anchor="middle" '
              f'letter-spacing="2" fill="{SILVER}" font-style="italic">There is order in the unseen.</text>'
            + hidden)
    save("i-opening.svg", W, H, "SUNLESS",
         "The SUNLESS seal: a circle implied only by rotating tangent lines, cut by a horizon. Below it the word "
         "SUNLESS appears as gaps in a field of fine lines. IV / Computer Engineering. Security, systems, detection. "
         "There is order in the unseen.", body, mobile=mobile)


# ---------------------------------------------------------------- I · the signal (Nullbyte)

def _timeline(data):
    def ts(s):
        return datetime.fromisoformat(s).replace(tzinfo=None)

    times = sorted({ts(e[1]) for e in data["entries"]} | {ts(f[2]) for f in data["findings"]})
    IDLE, BREAK = 300, 40
    knots, breaks, acc = {times[0]: 0.0}, [], 0.0
    for a, b in zip(times, times[1:]):
        gap = (b - a).total_seconds()
        acc += BREAK if gap > IDLE else gap
        if gap > IDLE:
            breaks.append((a, b, knots[a] + BREAK / 2))
        knots[b] = acc
    return (lambda s: knots[ts(s)] / acc), [(a, b, v / acc) for a, b, v in breaks]


def plate_signal(mobile=False):
    data = json.loads((ROOT / "data" / "nullbyte.json").read_text(encoding="utf-8"))
    frac, breaks = _timeline(data)
    if mobile:
        W, H, M = 720, 1480, 48
        cx, cy, r0, band, gapb = 360, 700, 92, 44, 10
        tx, ty = M, 96
    else:
        W, H, M = 1280, 720, 64
        cx, cy, r0, band, gapb = 400, 372, 80, 42, 10
        tx, ty = 760, 128
    a0, span = -90 + 12, 336  # leave a gate at twelve o'clock for the labels

    def ang(s):
        return a0 + frac(s) * span

    files = data["files"]
    out = []
    for i, name in enumerate(files):
        ri = r0 + i * (band + gapb)
        ro = ri + band
        mine = [e for e in data["entries"] if e[0] == name]
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{ro}" fill="none" stroke="{CHAR}"/>')
        out.append('<path d="' + "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, ri + 4, ang(e[1])), *P(cx, cy, ro, ang(e[1])))
                                         for e in mine) + f'" stroke="{SILVER}" stroke-opacity=".6"/>')
        ls = 15 if mobile else 11
        out.append(text(cx, cy - ri - band / 2 + ls / 3, roman(i + 1).lower(), ls, "g", 1, "middle"))
    r_out = r0 + len(files) * (band + gapb)
    sev = {"CRITICAL": 44, "HIGH": 30, "MEDIUM": 18, "LOW": 10}
    out.append('<path d="' + "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, r0 - 6, ang(f[2])), *P(cx, cy, r_out + sev[f[1]], ang(f[2])))
                                     for f in data["findings"]) + f'" stroke="{WHITE}" stroke-width="1" stroke-opacity=".85"/>')
    for a, b, f in breaks:
        g = a0 + f * span
        x1, y1 = P(cx, cy, r_out + 58, g)
        out.append("<path d=\"M{:.1f} {:.1f}L{:.1f} {:.1f}\" stroke=\"{}\" stroke-dasharray=\"2 3\"/>".format(*P(cx, cy, r0, g), *P(cx, cy, r_out + 50, g), SILVER))
        out.append(text(round(x1, 1), round(y1, 1), f"{round((b - a).total_seconds() / 60)} min idle", 15 if mobile else 11, "g", 1, "middle"))
    sl, scss = seal(cx, cy, r0 - 14, "n", inscription=False, horizon=1.25, weight=.8)
    gnomon = f'<path class="gn" d="M{cx} {cy}V{cy - r_out - 50}" stroke="{WHITE}" stroke-width="1" stroke-opacity=".55"/>'
    css = scss + f'.gn{{transform-origin:{cx}px {cy}px;animation:sr 30s linear infinite}}'
    counts = {}
    for f in data["findings"]:
        counts[f[1]] = counts.get(f[1], 0) + 1
    rings = [f"{roman(i + 1).lower():>3}  {f}  {sum(e[0] == f for e in data['entries'])}" for i, f in enumerate(files)]
    legend = " · ".join(f"{k.lower()} {counts[k]}" for k in ("CRITICAL", "HIGH", "MEDIUM") if k in counts)
    n_e, n_f, n_t = len(data["entries"]), len(data["findings"]), data["tests"]
    if mobile:
        head = header(tx, ty, "I", "THE SIGNAL", "NULLBYTE", "Security log analysis · Python CLI", True)
        figs = (figure(232, 290, str(n_e), "entries", 50, 18) + figure(452, 290, str(n_f), "findings", 50, 18)
                + figure(672, 290, str(n_t), "tests", 50, 18))
        notes = (lines_block(M, 1120, ["Web · SSH · syslog · Windows logs",
                                       "Brute force · injection · scanners",
                                       "Local by default · Geo-IP opt-in", legend], 22, 38)
                 + lines_block(M, 1296, rings, 17, 28, "g"))
        foot = text(M, H - 50, "→ github.com/Sunless-LFL/nullbyte", 22, "w", 1)
    else:
        head = header(tx, ty, "I", "THE SIGNAL", "NULLBYTE", "Security log analysis  ·  Python CLI", False)
        figs = (figure(tx + 150, 300, str(n_e), "log entries", 46, 11) + figure(tx + 300, 300, str(n_f), "findings", 46, 11)
                + figure(tx + 450, 300, str(n_t), "tests", 46, 11))
        notes = (lines_block(tx, 392, ["Reads web, SSH, syslog and Windows event logs.",
                                      "Flags brute force, injection, scanners and",
                                      "privilege escalation. Local by default;",
                                      "Geo-IP lookups are opt-in.", "", legend], 14, 26)
                 + lines_block(tx, 572, rings, 11, 18, "g"))
        foot = (text(tx, H - 40, "→ github.com/Sunless-LFL/nullbyte", 13, "w", 1))
    body = style(css) + crops(W, H) + head + figs + "".join(out) + sl + gnomon + notes + foot
    save("ii-signal.svg", W, H, "I, The Signal: Nullbyte",
         f"Nullbyte, a security log analysis CLI in Python. Dial: one real run on its four synthetic sample logs, "
         f"{n_e} entries, {n_f} findings ({legend}). {n_t} automated tests. Local by default; Geo-IP opt-in.",
         body, mobile=mobile)


# ---------------------------------------------------------------- II · the watcher (Win32)

READERS = ["AcroRd32.exe", "Acrobat.exe", "SumatraPDF.exe", "FoxitPDFReader.exe",
           "FoxitReader.exe", "msedge.exe", "chrome.exe"]
CHILDREN = ["cmd.exe", "powershell.exe", "pwsh.exe", "wscript.exe", "cscript.exe",
            "mshta.exe", "rundll32.exe", "regsvr32.exe"]
DEMO = ("SumatraPDF.exe", "cmd.exe")
RULE_CHECKS = 9  # Check(...) calls in test_rules.cpp


def radial_label(cx, cy, r, deg, s, size, cls):
    x, y = P(cx, cy, r, deg)
    rot = deg if -90 <= deg <= 90 else deg - 180
    anchor = "start" if -90 <= deg <= 90 else "end"
    c = f' class="{cls}"' if cls else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}"{c} text-anchor="{anchor}" dominant-baseline="middle" '
            f'transform="rotate({rot:.1f} {x:.1f} {y:.1f})">{s}</text>')


HEAD = "#c9ced2"  # illustrative pulse heads: brighter than SILVER, never the detection white


def watcher_network(cx, cy, R, rw, pa, ca, edges, hot, mobile):
    """Illustrative multi-agent traffic for plate II. None of it is data.

    Every node sends and receives: peer signals run between nodes of every kind
    (reader to reader, shell to shell, across), and relays run node -> instrument
    -> another node, the instrument flashing as it receives and redistributes.
    A synchronized wave crosses the whole network now and then. Pulses are silver
    with fading trails; the one white line (see plate_watcher) stays the only
    real, CI-reproduced detection and no pulse travels it.

    Negative delays put traffic in flight from the first frame. Every animated
    element is invisible when not animated, so reduced motion shows the static
    plate. Seeded, so the output is deterministic.
    """
    rng = random.Random(7)
    names = list(pa) + list(ca)
    ang = {**pa, **ca}
    pts = {n: P(cx, cy, R, a) for n, a in ang.items()}
    k = 1.45 if mobile else 1.0
    f = lambda v: f"{v:.1f}"  # noqa: E731
    out, css = [], []

    # -- pathways (static, faint): peer chords and spokes to the instrument
    def chord(a, b):
        (x1, y1), (x2, y2) = pts[a], pts[b]
        mid = (ang[a] + ang[b]) / 2 + (180 if abs(ang[a] - ang[b]) > 180 else 0)
        qx, qy = P(cx, cy, R * rng.uniform(.28, .5), mid)
        return f"M{f(x1)} {f(y1)}Q{f(qx)} {f(qy)} {f(x2)} {f(y2)}"

    demo = set(DEMO)
    pairs = []
    for shift in (1,):  # a derangement: every node sends one peer signal and receives one
        order = names[:]
        rng.shuffle(order)
        pairs += [(order[i], order[(i + shift) % len(order)]) for i in range(len(order))]
    pairs = [(a, b) for a, b in pairs if {a, b} != demo]
    chords = {(a, b): chord(a, b) for a, b in pairs}
    spoke_in = {n: "M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, R - 4, ang[n]), *P(cx, cy, rw + 6, ang[n]))
                for n in names}
    spoke_out = {n: "M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, rw + 6, ang[n]), *P(cx, cy, R - 4, ang[n]))
                 for n in names}
    out.append(f'<path d="{"".join(chords.values())}" fill="none" stroke="{SILVER}" stroke-opacity=".1"/>')
    out.append(f'<path d="{"".join(spoke_in.values())}" fill="none" stroke="{SILVER}" stroke-opacity=".07" '
               f'stroke-dasharray="2 5"/>')

    # -- one pulse: a bright head, a softer body and a long faint tail sharing one front
    layers = (("pg", 30, 9, HEAD, .16), ("ph", 16, 3, HEAD, 1), ("pt", 220, 1.6, SILVER, .3))

    def pulse(d, dur, delay, kf):
        for cls, _, width, colour, op in layers:
            out.append(f'<path class="{cls} {kf}" d="{d}" pathLength="1000" fill="none" stroke="{colour}" '
                       f'stroke-opacity="{op}" stroke-width="{width * k:.1f}" stroke-linecap="round" '
                       f'style="animation-duration:{dur:.1f}s;animation-delay:-{delay:.2f}s"/>')

    def halo(n, cls, dur, delay, r=7):
        x, y = pts[n]
        out.append(f'<circle class="{cls}" cx="{f(x)}" cy="{f(y)}" r="{r * k:.1f}" fill="none" stroke="{HEAD}" '
                   f'stroke-width="{1.1 * k:.1f}" style="animation-duration:{dur:.1f}s;animation-delay:-{delay:.2f}s"/>')

    # Travel keyframes: the front moves from 0 to 1000 + tail over a share of the cycle,
    # then every layer rests beyond the end of the path (invisible) until the next cycle.
    def travel(name, start, stop):
        rules = []
        for cls, length, *_ in layers:
            a, b = length, length - 1000 - layers[-1][1]
            rules.append(f"@keyframes {name}-{cls}{{0%,{start}%{{stroke-dashoffset:{a};opacity:1}}"
                         f"{stop}%,100%{{stroke-dashoffset:{b};opacity:1}}}}"
                         f".{cls}.{name}{{animation-name:{name}-{cls}}}")
        return "".join(rules)

    arrive = lambda start, stop: start + (stop - start) * 1000 / (1000 + layers[-1][1])  # noqa: E731
    css.append(".pg,.ph,.pb,.pt{opacity:0;animation-timing-function:linear;animation-iteration-count:infinite}"
               + "".join(f".{c}{{stroke-dasharray:{n} 3000}}" for c, n, *_ in layers))

    # Peer signals between nodes: send flash at the source, receive flash at the target.
    css.append(travel("pp", 0, 62))
    rx = arrive(0, 62)
    css.append(f"@keyframes sx{{0%{{opacity:.95}}14%,100%{{opacity:0}}}}"
               f"@keyframes rx{{0%,{rx - 4:.1f}%{{opacity:0}}{rx:.1f}%{{opacity:.95}}{rx + 14:.1f}%,100%{{opacity:0}}}}"
               ".sx,.rx{opacity:0;animation:sx 9s ease-out infinite}.rx{animation-name:rx}")
    for (a, b), d in chords.items():
        dur, delay = rng.uniform(5.5, 9.5), rng.uniform(0, 9.5)
        pulse(d, dur, delay, "pp")
        halo(a, "sx", dur, delay)
        halo(b, "rx", dur, delay, 9)

    # Relays: node -> instrument (receive) -> processing flash -> another node (redistribute).
    css.append(travel("ri", 0, 34) + travel("ro", 46, 80))
    land, deliver = arrive(0, 34), arrive(46, 80)
    css.append(f"@keyframes cf{{0%,{land - 2:.1f}%{{opacity:0}}{land + 1:.1f}%{{opacity:.9}}46%{{opacity:.5}}"
               f"56%,100%{{opacity:0}}}}"
               f"@keyframes dx{{0%,{deliver - 4:.1f}%{{opacity:0}}{deliver:.1f}%{{opacity:.95}}"
               f"{deliver + 14:.1f}%,100%{{opacity:0}}}}"
               ".cf,.dx{opacity:0;animation:cf 9s ease-out infinite}.dx{animation-name:dx}")
    senders = names[:]
    rng.shuffle(senders)
    for i, a in enumerate(senders):
        b = senders[(i + 5) % len(senders)]
        dur, delay = rng.uniform(6.5, 10), rng.uniform(0, 10)
        pulse(spoke_in[a], dur, delay, "ri")
        pulse(spoke_out[b], dur, delay, "ro")
        halo(a, "sx", dur, delay)
        halo(b, "dx", dur, delay, 9)
        out.append(f'<circle class="cf" cx="{cx}" cy="{cy}" r="{rw + 4 + (i % 3) * 3:.1f}" fill="none" '
                   f'stroke="{HEAD}" stroke-width="{1.2 * k:.1f}" '
                   f'style="animation-duration:{dur:.1f}s;animation-delay:-{delay:.2f}s"/>')

    # The instrument processes: an arc turning inside the watch.
    arc = 2 * math.pi * (rw - 14)
    out.append(f'<circle class="pa" cx="{cx}" cy="{cy}" r="{rw - 14:.1f}" fill="none" stroke="{SILVER}" '
               f'stroke-opacity=".5" stroke-width="{1.2 * k:.1f}" stroke-dasharray="{arc * .18:.1f} {arc:.1f}"/>')
    css.append(f".pa{{opacity:0;transform-origin:{cx}px {cy}px;animation:pa 3.2s linear infinite}}"
               "@keyframes pa{0%{opacity:.8;transform:rotate(0)}100%{opacity:.8;transform:rotate(360deg)}}")

    # Synchronized wave: from the instrument across the network every 13 s, first at about 1.2 s;
    # every node and every pathway answers as it passes.
    wave_s, first = 13, 1.2
    out.append(f'<circle class="wv" cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{HEAD}" '
               f'stroke-width="{1.4 * k:.1f}" vector-effect="non-scaling-stroke"/>')
    out.append(f'<path class="we" d="{"".join(chords.values())}{"".join(edges)}" fill="none" stroke="{SILVER}" '
               f'stroke-width="{.9 * k:.1f}"/>')
    out += [f'<circle class="wn" cx="{f(x)}" cy="{f(y)}" r="{11 * k:.1f}" fill="none" stroke="{HEAD}" '
            f'stroke-width="{1.2 * k:.1f}"/>' for x, y in pts.values()]
    timing = f"{wave_s}s ease-out infinite -{wave_s - first:.1f}s"
    css.append(f".wv{{opacity:0;transform-origin:{cx}px {cy}px;animation:wv {timing}}}"
               f".we,.wn{{opacity:0;animation:we {timing}}}.wn{{animation-name:wn}}"
               "@keyframes wv{0%{transform:scale(.25);opacity:0}3%{opacity:.6}"
               "16%{transform:scale(1);opacity:.45}24%{transform:scale(1.18);opacity:0}100%{opacity:0}}"
               "@keyframes we{0%,6%{opacity:0}14%{opacity:.32}30%,100%{opacity:0}}"
               "@keyframes wn{0%,13%{opacity:0}16%{opacity:.9}32%,100%{opacity:0}}")
    return "".join(out), "".join(css)


def plate_watcher(mobile=False):
    if mobile:
        W, H, M = 720, 1480, 48
        cx, cy, R, lab = 360, 820, 160, 18
    else:
        W, H, M = 1280, 720, 64
        cx, cy, R, lab = 870, 366, 184, 13
    # readers on the upper arc, children on the lower arc
    pa = {n: -158 + i * (136 / 6) for i, n in enumerate(READERS)}
    ca = {n: 22 + i * (136 / 7) for i, n in enumerate(CHILDREN)}
    edges, hot = [], ""
    for p, a1 in pa.items():
        for c, a2 in ca.items():
            x1, y1 = P(cx, cy, R, a1)
            x2, y2 = P(cx, cy, R, a2)
            d = f"M{x1:.1f} {y1:.1f}Q{cx} {cy} {x2:.1f} {y2:.1f}"
            if (p, c) == DEMO:
                hot = d
            else:
                edges.append(d)
    labels = "".join(radial_label(cx, cy, R + 14, a, n, lab, "w" if n in DEMO else "") for n, a in pa.items())
    labels += "".join(radial_label(cx, cy, R + 14, a, n, lab, "w" if n in DEMO else "") for n, a in ca.items())
    nodes = "".join('<circle cx="{:.1f}" cy="{:.1f}" r="2.2" fill="{}"/>'.format(*P(cx, cy, R, a), WHITE)
                    for a in list(pa.values()) + list(ca.values()))
    # the watch: 30 marks, the hand advances one mark per 2-second snapshot
    rw = R * .3
    marks = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, rw, i * 12 - 90), *P(cx, cy, rw - (7 if i % 5 == 0 else 3), i * 12 - 90))
                    for i in range(30))
    hand = f'<path class="hand" d="M{cx} {cy - rw + 9}V{cy - rw * .55}" stroke="{WHITE}" stroke-width="1.6"/>'
    net, net_css = watcher_network(cx, cy, R, rw, pa, ca, edges, hot, mobile)
    css = (f'.hand{{transform-origin:{cx}px {cy}px;animation:sr 60s steps(30) infinite}}'
           f'.mk{{transform-origin:{cx}px {cy}px;animation:sr 300s linear infinite reverse}}'
           # The one white signal: the pair CI reproduces. It flares now and then, never constantly.
           '.pl{stroke-dasharray:70 1000;opacity:0;animation:pl 17s cubic-bezier(.5,0,.5,1) infinite 3s}'
           '@keyframes pl{0%{stroke-dashoffset:70;opacity:0}3%{opacity:1}28%{stroke-dashoffset:-1000;opacity:1}'
           '29%,100%{opacity:0}}' + net_css)
    sl, scss = seal(cx, cy, rw * .5, "w", animate=True, inscription=False, horizon=1.9, weight=.7)
    n = len(READERS) * len(CHILDREN)
    if mobile:
        head = (text(M, 96, "II  —  THE WATCHER", 20, "g", 5) + text(M, 152, "WIN32 PROCESS", 40, "w", 8)
                + text(M, 200, "MONITOR", 40, "w", 8) + text(M, 242, "Process telemetry · C++17 · Win32 API", 22, "", 1))
        figs = (figure(232, 330, str(n), "pairs", 50, 18) + figure(452, 330, "2 s", "snapshot", 50, 18)
                + figure(672, 330, str(RULE_CHECKS), "rule checks", 50, 18))
        notes = lines_block(M, 1218, ["Readers above, shells below.", "A reader starting a shell raises",
                                      "[ALERT][HIGH]. White: the pair CI", "reproduces live on Windows.",
                                      "Silver pulses are illustrative."], 22, 38)
        foot = text(M, H - 50, "→ github.com/Sunless-LFL/win32-process-monitor", 20, "w", 1)
    else:
        head = header(M, 128, "II", "THE WATCHER", "WIN32 PROCESS MONITOR", "Process telemetry  ·  C++17  ·  Win32 API", False)
        figs = (figure(M + 120, 300, str(n), "watched pairs", 46, 11) + figure(M + 290, 300, "2 s", "snapshot", 46, 11)
                + figure(M + 440, 300, str(RULE_CHECKS), "rule checks", 46, 11))
        notes = lines_block(M, 392, ["Compares process snapshots every two seconds.",
                                     "A document reader (above) starting a shell or",
                                     "script host (below) raises [ALERT][HIGH].",
                                     "", "White: the pair CI reproduces on a Windows",
                                     "runner with a harmless helper process.",
                                     "Silver pulses are illustrative, not detections."], 14, 26)
        foot = (text(M, H - 72, "The hand at the centre advances once per snapshot.", 11, "g", 1)
                + text(M, H - 40, "→ github.com/Sunless-LFL/win32-process-monitor", 13, "w", 1))
    body = (style(css + scss) + crops(W, H) + head + figs + notes + foot
            + f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{CHAR}"/>'
            + f'<path d="{"".join(edges)}" fill="none" stroke="{SILVER}" stroke-opacity=".22"/>'
            + net
            + f'<path d="{hot}" fill="none" stroke="{WHITE}" stroke-width="1.4"/>'
            + f'<path class="pl" d="{hot}" pathLength="1000" fill="none" stroke="#fff" stroke-width="3"/>'
            + nodes + labels
            + f'<circle cx="{cx}" cy="{cy}" r="{rw + 3:.1f}" fill="#000"/><path class="mk" d="{marks}" stroke="{SILVER}"/>'
            + hand + sl)
    save("iii-watcher.svg", W, H, "II, The Watcher: Win32 Process Monitor",
         f"Win32 Process Monitor in C++17. Rule 01 links {len(READERS)} document readers to {len(CHILDREN)} shells "
         f"and script hosts, {n} pairs; snapshots every 2 seconds; {RULE_CHECKS} rule checks. SumatraPDF.exe to "
         "cmd.exe is highlighted in white: CI reproduces it live on Windows. The silver signals passing "
         "between the nodes and through the central instrument, and the waves across the network, are "
         "illustrative animation, not monitored activity or detections.", body, mobile=mobile)


# ---------------------------------------------------------------- III · the cipher (password tool)

CHARSET = "abcdefghijklmnopqrstuvwxyz"
MAX_LEN = 5
SAMPLE = "umbra"


def generate(index):
    """Same bijective base-26 enumeration as main.cpp."""
    index += 1
    out = ""
    while index > 0:
        index -= 1
        out = CHARSET[index % 26] + out
        index //= 26
    return out


def plate_cipher(mobile=False):
    space = sum(26 ** k for k in range(1, MAX_LEN + 1))
    idx = 0
    for c in SAMPLE:
        idx = idx * 26 + CHARSET.index(c) + 1
    idx -= 1
    assert generate(idx) == SAMPLE and space == 12356630
    digest = hashlib.sha256(SAMPLE.encode()).hexdigest()
    if mobile:
        W, H, M = 720, 1400, 48
        cx, cy, r1, dr, fs = 360, 700, 92, 46, 15
    else:
        W, H, M = 1280, 720, 64
        cx, cy, r1, dr, fs = 400, 372, 84, 42, 12
    rings, css = [], []
    for k in range(MAX_LEN):           # k = 0 is the last character (innermost, fastest)
        r = r1 + k * dr
        glyphs = "".join(radial_char(cx, cy, r, -90 + i * 360 / 26, ch, fs) for i, ch in enumerate(CHARSET))
        rings.append(f'<circle cx="{cx}" cy="{cy}" r="{r + dr / 2:.1f}" fill="none" stroke="{CHAR}"/>'
                     f'<g class="d{k}">{glyphs}</g>')
    motion, mcss = cipher_motion(cx, cy, r1, dr, fs, mobile)
    css.append(mcss)
    pointer = f'<path d="M{cx} {cy - r1 + 18}V{cy - r1 - (MAX_LEN - 1) * dr - 22}" stroke="{WHITE}" stroke-width="1.2" stroke-opacity=".8"/>'
    sl, scss = seal(cx, cy, r1 - 34, "c", inscription=False, horizon=1.3, weight=.8)
    scss += f".rotc{{animation-duration:32s}}"
    hexrows = [digest[i:i + 16] for i in range(0, 64, 16)]
    if mobile:
        head = (text(M, 96, "III  —  THE CIPHER", 20, "g", 5) + text(M, 152, "PASSWORD SECURITY", 38, "w", 7)
                + text(M, 198, "ANALYSIS TOOL", 38, "w", 7) + text(M, 240, "Exhaustive search · SHA-256 · C++", 22, "", 1))
        figs = (figure(136, 330, "26", "symbols", 50, 18) + figure(300, 330, "≤ 5", "length", 50, 18)
                + figure(672, 330, f"{space:,}", "candidates", 44, 18))
        hx = (text(M, 1030, f"sha256(\"{SAMPLE}\")", 20, "g", 1)
              + "".join(text(M, 1072 + i * 34, " ".join(r[j:j + 4] for j in range(0, 16, 4)), 24, "w", 2) for i, r in enumerate(hexrows))
              + text(M, 1232, f"recovered at candidate {idx + 1:,}", 22, "", 1)
              + text(M, 1270, "dictionary phase: in development", 20, "g", 1)
              + text(M, 1308, "illustrative motion: no live search", 20, "", 1))
        foot = text(M, H - 50, "→ …/password-security-analysis-tool", 22, "w", 1)
    else:
        head = header(760, 128, "III", "THE CIPHER", "PASSWORD ANALYSIS", "Exhaustive search  ·  SHA-256 (OpenSSL)  ·  C++", False)
        figs = (figure(760 + 66, 300, "26", "symbols", 46, 11) + figure(760 + 190, 300, "≤ 5", "length", 46, 11)
                + figure(1216, 300, f"{space:,}", "candidates", 40, 11))
        hx = (text(760, 392, f"sha256(\"{SAMPLE}\")", 12, "g", 1)
              + "".join(text(760, 420 + i * 24, " ".join(r[j:j + 4] for j in range(0, 16, 4)), 16, "w", 3) for i, r in enumerate(hexrows))
              + text(760, 540, f"Recovered at candidate {idx + 1:,} of the bijective", 14, "", 1)
              + text(760, 564, "base-26 enumeration. Dictionary phase in development.", 14, "", 1))
        foot = (text(760, H - 72, "Illustrative motion: the dials show no live search.", 12, "", 1)
                + text(760, H - 40, "→ github.com/Sunless-LFL/password-security-analysis-tool", 13, "w", 1))
    body = (style("".join(css) + scss) + crops(W, H) + head + figs + "".join(rings) + motion + pointer + sl
            + hx + foot)
    save("iv-cipher.svg", W, H, "III, The Cipher: Password Security Analysis Tool",
         f"Password Security Analysis Tool in C++: exhaustive search over 26 lowercase symbols up to length 5 "
         f"({space:,} candidates), compared by SHA-256. Five letter dials turn at their own speeds, innermost "
         f"fastest, and align now and then on the reading axis; the motion is illustrative, not a live search. "
         f"sha256 of '{SAMPLE}' is {digest}; it is candidate {idx + 1:,}. Dictionary phase in development.",
         body, mobile=mobile)


def cipher_motion(cx, cy, r1, dr, fs, mobile):
    """Illustrative motion for plate III; it shows no live search, count or speed.

    The five dials turn continuously at their own speeds (innermost fastest,
    alternating directions) on one 60 s cycle. Twice per cycle they ease into
    alignment on the reading axis: on "aaaaa" and on the sample word. Every
    keyframe value is a whole number of glyph steps and the cycle ends on a
    whole number of turns, so the loop has no visible reset. Letters brighten
    as they cross the reading axis; a hand sweeps, a clock ring turns and
    pulses hop between the rings. New elements are invisible when not
    animated, so reduced motion keeps the static plate.
    """
    rng = random.Random(3)
    T, delay, step = 60, 7.0, 360 / 26
    outer = r1 + (MAX_LEN - 1) * dr + dr / 2
    ease = "cubic-bezier(.45,0,.55,1)"
    css, out = [], []
    lit = []
    for k in range(MAX_LEN):
        turns, sign = MAX_LEN - k, (1 if k % 2 == 0 else -1)
        letter = SAMPLE[MAX_LEN - 1 - k]          # the outermost dial holds the first character
        a = sign * turns * 360 - CHARSET.index(letter) * step   # the sample letter on the axis
        b = sign * 2 * turns * 360                              # back to "a" on a whole turn
        css.append(f"@keyframes c{k}{{0%,4%{{transform:rotate(0deg)}}46%,54%{{transform:rotate({a:.4f}deg)}}"
                   f"96%,100%{{transform:rotate({b}deg)}}}}"
                   f".d{k}{{transform-origin:{cx}px {cy}px;animation:c{k} {T}s {ease} infinite -{delay}s}}")
        glyphs = "".join(radial_char(cx, cy, r1 + k * dr, -90 + i * step, ch, fs) for i, ch in enumerate(CHARSET))
        lit.append(f'<g class="d{k}">{glyphs}</g>')
    # Lit copies of the dials, seen only through a narrow window on the reading axis.
    w = fs * 1.15
    top, bottom = cy - outer, cy - r1 + dr / 2
    out.append(f'<clipPath id="axis"><rect x="{cx - w / 2:.1f}" y="{top:.1f}" width="{w:.1f}" '
               f'height="{bottom - top:.1f}"/></clipPath>')
    out.append(f'<g class="lit" clip-path="url(#axis)" fill="{WHITE}">'
               f'<rect x="{cx - w / 2:.1f}" y="{top:.1f}" width="{w:.1f}" height="{bottom - top:.1f}" '
               f'fill="#000"/><g class="lw">{"".join(lit)}</g></g>')
    css.append(".lit{opacity:0;animation:on 1s infinite}.lw text{fill:#fff}@keyframes on{0%,100%{opacity:1}}")
    # The alignment glow: the reading window brightens while the dials hold.
    out.append(f'<rect class="al" x="{cx - w / 2 - 3:.1f}" y="{top:.1f}" width="{w + 6:.1f}" '
               f'height="{bottom - top:.1f}" fill="none" stroke="{SILVER}" stroke-width="1"/>')
    css.append(f".al{{opacity:0;animation:al {T}s linear infinite -{delay}s}}"
               "@keyframes al{0%,4%{opacity:.7}8%,42%{opacity:0}46%,54%{opacity:.9}58%,92%{opacity:0}96%,100%{opacity:.7}}")
    # The clock ring around the seal turns; the hand sweeps with a fading trail.
    rc = r1 - 24
    ticks = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, rc, i * 6), *P(cx, cy, rc - (6 if i % 5 == 0 else 3), i * 6))
                    for i in range(60))
    out.append(f'<path class="ck" d="{ticks}" stroke="{SILVER}" stroke-width=".8"/>')
    css.append(f".ck{{opacity:0;transform-origin:{cx}px {cy}px;animation:ck 48s linear infinite reverse}}"
               "@keyframes ck{0%{opacity:.75;transform:rotate(0)}100%{opacity:.75;transform:rotate(360deg)}}")
    trail = "".join(f'<path d="M{cx} {cy - rc + 8:.1f}V{cy - outer + 4:.1f}" stroke="{SILVER}" '
                    f'stroke-width="{1.4 if i == 0 else 1}" stroke-opacity="{.85 * (1 - i / 7):.2f}" '
                    f'transform="rotate({-i * 2.2:.1f} {cx} {cy})"/>' for i in range(7))
    out.append(f'<g class="hd">{trail}</g>')
    css.append(f".hd{{opacity:0;transform-origin:{cx}px {cy}px;animation:hd 12s linear infinite}}"
               "@keyframes hd{0%{opacity:.6;transform:rotate(0)}100%{opacity:.6;transform:rotate(360deg)}}")
    # Pulses hopping between neighbouring rings.
    css.append("@keyframes hp{0%{stroke-dashoffset:14;opacity:1}38%{stroke-dashoffset:-1000;opacity:1}"
               "39%,100%{stroke-dashoffset:-1000;opacity:0}}"
               ".hp{opacity:0;stroke-dasharray:14 2000;animation:hp 5s linear infinite}")
    for _ in range(18):
        k = rng.randrange(MAX_LEN - 1)
        ang = rng.choice([a for a in range(-80, 270, 7) if abs(a + 90) > 10])
        ra, rb = r1 + k * dr + dr / 2, r1 + (k + 1) * dr + dr / 2
        if rng.random() < .5:
            ra, rb = rb, ra
        d = "M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, ra, ang), *P(cx, cy, rb, ang))
        out.append(f'<path class="hp" d="{d}" pathLength="1000" stroke="{WHITE}" stroke-width="{2.2 if mobile else 1.8}" '
                   f'stroke-linecap="round" style="animation-duration:{rng.uniform(3, 7):.1f}s;'
                   f'animation-delay:-{rng.uniform(0, 7):.1f}s"/>')
    return "".join(out), "".join(css)


def radial_char(cx, cy, r, deg, ch, size):
    x, y = P(cx, cy, r, deg)
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="middle" dominant-baseline="middle" '
            f'transform="rotate({deg + 90:.1f} {x:.1f} {y:.1f})">{ch}</text>')


# ---------------------------------------------------------------- IV · the archive (directory)

ARCHIVE = [
    ("IV·1", "FITCOACH-ANDROID", "Guided workouts on Android", "JAVA · XML", "TEAM PROJECT", "FitCoach-Android"),
    ("IV·2", "CARPOOLING", "Trip search and atomic seat booking", "PHP · LARAVEL", "", "carpooling"),
    ("IV·3", "RECONAN", "OSINT platform · contributed the Docker Compose setup", "JAVA",
     "FORK OF SBAI-YOUNESS/RECONAN", "ReConan"),
]


def wrap(s, n):
    out, line = [], ""
    for word in s.split():
        if line and len(line) + 1 + len(word) > n:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return out + [line]


def sigil(cx, cy, r, name, uid):
    """A small star polygon unique to each project, derived from its name."""
    h = hashlib.sha256(name.encode()).digest()
    n = (5, 7, 8, 9, 10, 11, 12)[h[0] % 7]
    qs = [q for q in range(2, (n + 1) // 2) if math.gcd(n, q) == 1]
    q = qs[h[1] % len(qs)]
    rot = h[2] % 360
    pts = [P(cx, cy, r, rot + i * q * 360 / n) for i in range(n + 1)]
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return (f'<circle cx="{cx}" cy="{cy}" r="{r + 6}" fill="none" stroke="{GREY}" stroke-width=".7"/>'
            f'<path d="{d}" fill="none" stroke="{SILVER}" stroke-width=".9"/>'
            f'<path d="M{cx - r - 12} {cy}H{cx + r + 12}" stroke="{WHITE}" stroke-width=".8"/>')


def plate_archive(mobile=False):
    if mobile:
        W, H = 720, 150
        hdr = (crops(W, H) + text(48, 92, "IV  —  THE ARCHIVE", 22, "g", 6)
               + text(672, 92, "OTHER WORKS", 18, "g", 4, "end"))
    else:
        W, H = 1280, 110
        hdr = crops(W, H) + text(64, 66, "IV  —  THE ARCHIVE", 13, "g", 5) + text(1216, 66, "OTHER WORKS", 11, "g", 4, "end")
    save("v-archive.svg", W, H, "IV, The Archive", "Other engineering works.", hdr, mobile=mobile)
    for cat, name, desc, tech, role, slug in ARCHIVE:
        if mobile:
            lines = wrap(desc, 36)
            W = 720
            y = 170
            body = (f'<path d="M48 1H672" stroke="{CHAR}"/>' + sigil(96, 120, 34, slug, cat)
                    + text(160, 82, cat, 18, "g", 3) + text(160, 128, name, 32, "w", 5))
            for line in lines:
                body += text(160, y, line, 20, "", 1)
                y += 32
            body += text(160, y + 8, tech, 17, "g", 2)
            if role:
                y += 40
                body += text(160, y + 8, role, 15 if len(role) > 24 else 17, "g", 2)
            H = y + 50
        else:
            W, H = 1280, 120
            body = (f'<path d="M64 1H1216" stroke="{CHAR}"/>' + sigil(118, 60, 26, slug, cat)
                    + text(180, 52, cat, 11, "g", 3) + text(260, 52, name, 22, "w", 6)
                    + text(260, 82, desc, 14, "", 1)
                    + text(1216, 52, tech, 11, "g", 3, "end")
                    + (text(1216, 82, role, 11, "g", 3, "end") if role else ""))
        save(f"v-{slug.lower()}.svg", W, H, f"{cat}: {slug}",
             f"{slug}: {desc}. {tech.title()}." + (f" {role.capitalize().replace('Sbai-youness/reconan', 'SBAI-Youness/ReConan')}." if role else ""),
             body, mobile=mobile)


# ---------------------------------------------------------------- EIDOLON (transmission)

def impossible(cx, cy, size, n=6):
    """An impossible triangle of 3(n-1) isometric cubes.

    In isometric projection the x, y and z axes sum to zero, so a chain of
    cubes stepping +x, then +y, then +z returns to its start. Drawing the first
    cube last puts it in front of the cube that is really behind it.
    Returns (faces, points): faces as (shade, polygon), points on visible edges.
    """
    ex, ey, ez = (math.sqrt(3) / 2, .5), (-math.sqrt(3) / 2, .5), (0, -1)

    def pr(x, y, z):  # rotated a quarter turn so the figure stands on its base
        px, py = x * ex[0] + y * ey[0] + z * ez[0], x * ex[1] + y * ey[1] + z * ez[1]
        return (py, -px)

    cells = [(i, 0, 0) for i in range(n)] + [(n - 1, j, 0) for j in range(1, n)] \
        + [(n - 1, n - 1, k) for k in range(1, n - 1)]
    order = sorted(cells[1:], key=lambda c: sum(c)) + [cells[0]]
    raw = []
    for x, y, z in order:
        top = [pr(x, y, z + 1), pr(x + 1, y, z + 1), pr(x + 1, y + 1, z + 1), pr(x, y + 1, z + 1)]
        fx = [pr(x + 1, y, z), pr(x + 1, y + 1, z), pr(x + 1, y + 1, z + 1), pr(x + 1, y, z + 1)]
        fy = [pr(x, y + 1, z), pr(x + 1, y + 1, z), pr(x + 1, y + 1, z + 1), pr(x, y + 1, z + 1)]
        raw += [("t", top), ("x", fx), ("y", fy)]
    xs = [q[0] for _, f in raw for q in f]
    ys = [q[1] for _, f in raw for q in f]
    k = size / max(max(xs) - min(xs), max(ys) - min(ys))
    ox, oy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    faces = [(sh, [(cx + (qx - ox) * k, cy + (qy - oy) * k) for qx, qy in f]) for sh, f in raw]
    pts = {}
    for _, f in faces:
        for (x1, y1), (x2, y2) in zip(f, f[1:] + f[:1]):
            for t in (0, .25, .5, .75):
                q = (round(x1 + (x2 - x1) * t, 1), round(y1 + (y2 - y1) * t, 1))
                pts[q] = True
    return faces, list(pts)


def plate_eidolon(mobile=False):
    if mobile:
        W, H, M = 720, 1300, 48
        cx, cy, S = 360, 600, 470
    else:
        W, H, M = 1280, 760, 64
        cx, cy, S = 860, 400, 470
    faces, pts = impossible(cx, cy, S * .82, 5)
    rng = random.Random(1213)
    dots = []
    for k, (x, y) in enumerate(pts):
        a = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(60, 260)
        dx, dy = math.cos(a) * dist, math.sin(a) * dist
        delay = -(rng.uniform(0, 1.4))
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.choice([.9, 1.2, 1.6])}" '
                    f'style="--x:{dx:.0f}px;--y:{dy:.0f}px;animation-delay:{delay:.2f}s"/>')
    shade = {"t": "#17191b", "x": "#0b0c0d", "y": "#030303"}
    solid = "".join(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in f)}Z" fill="{shade[sh]}"/>' for sh, f in faces)
    # hidden connections between distant particles
    links = []
    for _ in range(26):
        (x1, y1), (x2, y2) = rng.sample(pts, 2)
        links.append(f'<path class="ln" style="animation-delay:{-rng.uniform(0, 14):.1f}s" d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}"/>')
    css = ('.pt circle{fill:#eef1f3;animation:as 14s cubic-bezier(.45,0,.2,1) infinite}'
           '@keyframes as{0%{transform:translate(var(--x),var(--y));opacity:.12}'
           '42%,78%{transform:translate(0,0);opacity:1}100%{transform:translate(var(--x),var(--y));opacity:.12}}'
           '.ol{animation:ol 14s ease-in-out infinite}@keyframes ol{0%,30%{opacity:.05}50%,76%{opacity:1}100%{opacity:.05}}'
           '.ln{stroke:#a4aaaf;stroke-width:.5;fill:none;opacity:0;animation:ln 14s ease-in-out infinite}'
           '@keyframes ln{45%{opacity:0}60%{opacity:.35}80%{opacity:0}}'
           '.fl{animation:fl 7s steps(1) infinite}@keyframes fl{0%,91%,95%{opacity:1}93%,97%{opacity:.25}}')
    sl, scss = seal(M + 30 if not mobile else W - 90, 96 if not mobile else 110, 26, "e", animate=False,
                    inscription=False, horizon=1.6, weight=.8)
    checksum = hashlib.sha256(b"EIDOLON").hexdigest()
    if mobile:
        name_w, name_h, name_g = 66, 92, 22
        nx = (W - word_width("EIDOLON", name_w, name_g)) / 2
        ny = 950
        info = (text(M, 120, "TRANSMISSION · INCOMING", 18, "g", 5)
                + text(M, 160, "PROJECT / III", 24, "w", 6)
                + text(W / 2, 1100, "STATUS: IN DEVELOPMENT", 22, "", 6, "middle")
                + text(W / 2, 1140, "XII.MMXXVI", 22, "g", 8, "middle")
                + f'<text x="{W / 2}" y="1210" font-size="28" class="n" text-anchor="middle" font-style="italic" fill="{WHITE}">Every action leaves a ghost.</text>'
                + text(W / 2, H - 48, "H¹ ≠ 0", 18, "g", 4, "middle"))
    else:
        name_w, name_h, name_g = 50, 70, 18
        nx, ny = M, 300
        info = (text(M + 76, 92, "TRANSMISSION · INCOMING", 12, "g", 5)
                + text(M + 76, 116, "PROJECT / III", 14, "w", 6)
                + text(M, 430, "STATUS: IN DEVELOPMENT", 14, "", 6)
                + text(M, 462, "XII.MMXXVI", 14, "g", 8)
                + f'<text x="{M}" y="560" font-size="22" class="n" font-style="italic" fill="{WHITE}">Every action leaves a ghost.</text>'
                + text(M, H - 72, "checksum  " + " ".join(checksum[i:i + 8] for i in range(0, 32, 8)), 10, "g", 2)
                + text(M, H - 48, "H¹(figure) ≠ 0", 10, "g", 4))
    name = stroke_path(wordmark(nx, ny, name_h, name_w, name_g, 1.4, "EIDOLON"))
    body = (style(css + scss) + crops(W, H) + sl + info
            + f'<path class="fl" d="{name}" fill="none" stroke="{WHITE}" stroke-width="1.6" stroke-linecap="round"/>'
            + f'<g class="ol" stroke="{SILVER}" stroke-width=".7" stroke-linejoin="round">{solid}</g>'
            + "".join(links) + f'<g class="pt">{"".join(dots)}</g>')
    save("vi-eidolon.svg", W, H, "EIDOLON. Project III. In development.",
         "An encrypted transmission. Silver particles drift together into an impossible triangle and apart again. "
         "EIDOLON. Project / III. Status: in development. XII.MMXXVI. Every action leaves a ghost.", body, mobile=mobile)


# ---------------------------------------------------------------- closing

def plate_closing(mobile=False):
    if mobile:
        W, H = 720, 760
        scx, scy, R, xs, n, spread = 360, 360, 150, 0, 25, 10
    else:
        W, H = 1280, 520
        scx, scy, R, xs, n, spread = 900, 250, 150, 64, 25, 7.5
    hx = R * 1.42
    join_x = scx - hx

    def smooth(x, a, b):
        k = max(0.0, min(1.0, (x - a) / (b - a)))
        return k * k * (3 - 2 * k)

    paths = []
    if mobile:
        # lines descend from the top edge and bend into the horizon from the left
        for i in range(n):
            x0 = 60 + i * (600 / (n - 1))
            pts = []
            for k in range(0, 101):
                t = k / 100
                s = smooth(t, .1, .95)
                x = x0 + (join_x - x0) * s
                y = 40 + (scy - 40) * t + 6 * math.sin(i * .9 + t * 7) * (1 - s)
                pts.append(f"{x:.1f} {y:.2f}")
            paths.append("M" + "L".join(pts))
    else:
        for i in range(n):
            y0 = scy + (i - (n - 1) / 2) * spread
            amp = 2.2 + 3.2 * ((i * 7) % 5) / 4
            k = 0.010 + 0.004 * ((i * 3) % 7) / 6
            pts = []
            for x in range(xs, int(join_x) + 1, 4):
                s = smooth(x, 160, join_x - 40)
                pts.append(f"{x} {scy + (y0 - scy) * (1 - s) + amp * math.sin(k * x + i * .9) * (1 - s):.2f}")
            paths.append("M" + "L".join(pts))
    field = "".join(f'<path d="{d}"/>' for d in paths)
    pulses = "".join(f'<path class="p" style="animation-delay:{(i * 0.43) % 9:.2f}s" d="{d}" pathLength="1000"/>'
                     for i, d in enumerate(paths) if i % 3 == 0)
    sl, scss = seal(scx, scy, R, "x")
    css = scss + ('.p{fill:none;stroke:#fff;stroke-width:1.6;stroke-dasharray:22 1000;'
                  'animation:p 9s cubic-bezier(.3,0,.7,1) infinite both}'
                  '@keyframes p{0%{stroke-dashoffset:22;opacity:0}8%{opacity:1}88%{opacity:1}100%{stroke-dashoffset:-1000;opacity:0}}')
    fx0 = xs if not mobile else 0
    ty = H - (56 if not mobile else 80)
    stars, st_css = sky(W, H, [(0, scy - R * 1.2, W, scy + R * 1.2), (0, ty - 40, W, H)], seed=26)
    css += st_css
    body = (style(css) + f'<defs>{fade("cf", fx0 - 200, join_x + 600, .9)}</defs>' + crops(W, H) + stars
            + f'<g fill="none" stroke="url(#cf)" stroke-width=".8" stroke-opacity=".75">{field}</g>' + pulses + sl
            + f'<text x="{W / 2}" y="{ty}" font-size="{15 if not mobile else 26}" text-anchor="middle" letter-spacing="3" '
              f'fill="{SILVER}">Nothing escapes the signal.</text>')
    save("ix-closing.svg", W, H, "Nothing escapes the signal.",
         "The field of lines from the opening converges and becomes the horizon of the SUNLESS seal. "
         "Nothing escapes the signal.", body, mobile=mobile)


if __name__ == "__main__":
    for mobile in (False, True):
        plate_opening(mobile)
        plate_signal(mobile)
        plate_watcher(mobile)
        plate_cipher(mobile)
        plate_archive(mobile)
        plate_eidolon(mobile)
        plate_closing(mobile)
    print("archive plates written")
