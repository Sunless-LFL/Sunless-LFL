"""Rebuild the SUNLESS vector artwork with Python 3.10+."""
import math
import random
from pathlib import Path
from xml.etree import ElementTree

OUT = Path("assets")
OUT.mkdir(exist_ok=True)
rng = random.Random(701)
STYLE = """<defs>
<radialGradient id="halo"><stop stop-color="#f9eaff"/><stop offset=".39" stop-color="#c799ff"/>
<stop offset=".48" stop-color="#782bff"/><stop offset=".70" stop-color="#361479"/><stop offset="1" stop-color="#0a0814" stop-opacity="0"/></radialGradient>
<linearGradient id="edge" x2=".8" y2="1"><stop stop-color="#8450ff"/><stop offset=".42" stop-color="#fff"/><stop offset=".68" stop-color="#a967ff"/><stop offset="1" stop-color="#230f5a"/></linearGradient>
<linearGradient id="ink" x2=".1" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#c3adff"/></linearGradient>
<linearGradient id="disc" x2=".82" y2="1"><stop stop-color="#291552"/><stop offset=".55" stop-color="#0b0816"/><stop offset="1" stop-color="#040308"/></linearGradient>
<style>text{font-family:DejaVu Sans,Arial,sans-serif} .mono{font-family:DejaVu Sans Mono,monospace}
@media(prefers-reduced-motion:reduce){.motion{display:none}}</style></defs>"""


def save(name, w, h, title, content):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><title>{title}</title>{STYLE}<rect width="{w}" height="{h}" fill="#0a0814" rx="24"/>{content}</svg>'
    ElementTree.fromstring(svg)
    (OUT / f"{name}.svg").write_text(svg + "\n", encoding="utf8")


def label(x, y, value, size, color="#f2eeff", extra=""):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" {extra}>{value}</text>'


def orbit(radius, speed, angle):
    return f"""<g transform="rotate({angle})">
    <ellipse rx="{radius}" ry="{radius*.32}" fill="none" stroke="#b095ff" stroke-opacity=".45"/>
    <g class="motion"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="{speed}s" repeatCount="indefinite"/>
    <path d="M-5 -{radius}h10M0 -{radius-5}v-10" stroke="#aaffef" stroke-width="2"/></g></g>"""


def hero():
    art = '<g transform="translate(777 181)"><circle r="284" fill="url(#halo)"/>'
    for _ in range(230):
        x, y = rng.randrange(-735, 239), rng.randrange(-155, 166)
        art += f'<circle cx="{x}" cy="{y}" r="{rng.choice([.5,.75,1.1])}" fill="#c7a8ff" opacity="{rng.uniform(.18,.8):.2f}"/>'
    art += '<g stroke="#c9a9ff" opacity=".55">'
    for i in range(120):
        art += f'<path transform="rotate({i*3})" d="M0 -152v{10 if i%5==0 else 3}"/>'
    art += '</g><circle r="125" fill="url(#disc)" stroke="url(#edge)" stroke-width="3"/>'
    art += '<circle r="116" fill="none" stroke="#40236b" stroke-dasharray="1 7"/>'
    art += orbit(226, 34, -22) + orbit(164, 22, 51)
    art += """<g fill="none" stroke="url(#edge)" stroke-width="11">
    <path d="M42 -36H-17L-39 -13L-28 -2H21L36 13L14 36H-42"/>
    <path d="M23 -55L5 -36M-23 55L-5 36"/></g>
    <circle cx="-91" cy="-86" r="5" fill="white"/>
    <path d="M-123 -86H-59M-91 -114V-58" stroke="white"/>
    </g>"""
    art += label(52, 72, "IYAD BENCHAGRA", 19, "#be9eff", 'class="mono" letter-spacing="4"')
    glyph = {"S":"M52 0H10L0 10V22L10 32H42L52 42V54L42 64H0",
             "U":"M0 0V53L11 64H41L52 53V0", "N":"M0 64V0L52 64V0",
             "L":"M0 0V64H52", "E":"M52 0H0V64H52M0 32H42"}
    for idx, char in enumerate("SUNLESS"):
        art += f'<path transform="translate({58+idx*73} 130)" d="{glyph[char]}" fill="none" stroke="url(#ink)" stroke-width="10" stroke-linejoin="bevel"/>'
    art += label(53, 255, "Detection engineering  /  Systems", 26)
    art += '<path d="M54 302h78l8 -10l10 19l11 -33l11 24h370" stroke="#9f70ff" stroke-width="2" fill="none"/>'
    art += '<circle class="motion" r="3" fill="#76ffe1"><animateMotion path="M54 302h78l8 -10l10 19l11 -33l11 24h370" dur="6s" repeatCount="indefinite"/></circle>'
    save("sunless", 1040, 364, "SUNLESS · Iyad Benchagra · Detection engineering and systems", art)


def card(name, title, line, stack, icon, number):
    art = '<circle cx="445" cy="29" r="142" fill="url(#halo)" opacity=".45"/>'
    art += f'<g transform="translate(408 26)" stroke="#e1d3ff" stroke-width="3" stroke-linejoin="round" fill="none"><path d="{icon}"/></g>'
    art += label(30, 45, f"0{number}   /   {stack}", 17, "#bd9aff", 'class="mono"')
    art += label(28, 107, title, 37, "#faf7ff", 'font-weight="bold"')
    art += label(30, 154, line, 21, "#d5ccec")
    art += '<path d="M30 190H480M467 181L480 190L467 199" stroke="#9971f9" stroke-width="2" fill="none"/>'
    save(name, 510, 220, title + " · " + line, art)


def evidence():
    art = ""
    for i, (count, title) in enumerate([("115", "Nullbyte tests"), ("216", "Workout prescriptions"), ("3", "Python versions")]):
        x = 35 + 338*i
        art += f'<g transform="translate({x} 44)" stroke="#be92ff" stroke-width="3" fill="none">'
        art += '<path d="M8 0H46V15C46 48 8 48 8 15ZM8 5H0Q0 27 12 26M46 5H54Q54 27 42 26M27 40V52M13 53H41"/>'
        art += f'<path class="motion" d="M27 7L30 15L38 18L30 21L27 29L24 21L16 18L24 15Z" fill="#bc94ff"><animate attributeName="opacity" values="1;.25;1" begin="{i}s" dur="4s" repeatCount="indefinite"/></path></g>'
        art += label(x+74, 64, count, 35, "#eee6ff", 'font-weight="bold"')
        art += label(x+74, 96, title, 20, "#d4c7ea")
    save("evidence", 1040, 141, "Verified project milestones, December 2026", art)


if __name__ == "__main__":
    hero()
    evidence()
    card("nullbyte", "Nullbyte", "Turn raw logs into findings.", "PYTHON", "M0 29H14L23 9L34 46L44 21L51 29H68", 1)
    card("win32", "Process Monitor", "Compare Windows snapshots.", "C++ 17", "M21 2H45V18H21ZM33 18V30M10 42V30H56V42M0 42H20V56H0ZM46 42H66V56H46Z", 2)
    card("fitcoach", "FitCoach", "Plan a session. Track each set.", "JAVA + XML", "M3 28H63M10 12H20V44H10ZM46 12H56V44H46ZM2 19V37M64 19V37", 3)
    card("rides", "Sunless Express", "Follow a seat from search to refund.", "LARAVEL", "M5 9H46Q67 9 58 25Q54 32 46 32H20Q0 32 9 49H55M45 40L55 49L45 58", 4)

