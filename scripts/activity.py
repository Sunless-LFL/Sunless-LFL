"""Plate V, the chronicle: public activity, drawn from GitHub's own API. No third-party services.

    GH_TOKEN=... python scripts/activity.py           # fetch and render
    python scripts/activity.py --from data/activity.json   # render a saved snapshot

Writes plates/vii-chronicle.svg (and plates/m/) and data/activity.json. The
year is a sky: every day is a point on one of seven rings (one per weekday),
going clockwise from the top. Active days are stars, their size proportional
to the square root of that day's contributions, joined in date order.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
import urllib.request
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from archive import P, SEAL_KEYFRAMES as SEAL_CSS, seal  # noqa: E402
from plates import CHAR, GREY, SILVER, WHITE, crops, figure, save, text  # noqa: E402


def style(css):
    return f"<style>{css}</style>"

ROOT = Path(__file__).resolve().parent.parent
USER = "Sunless-LFL"
QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: [OWNER]) {
      pageInfo { hasNextPage }
      nodes { isFork }
    }
    contributionsCollection {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""
LEDGER = 5


def validate_dates(days):
    """Refuse a calendar with gaps or repeated dates rather than misplace a day."""
    if not days:
        raise ValueError("Missing calendar")
    first = dt.date.fromisoformat(days[0][0])
    for index, (date, _) in enumerate(days):
        if dt.date.fromisoformat(date) != first + dt.timedelta(days=index):
            raise ValueError("Calendar gap or duplicate")


def _get(url, token, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                 {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                                  "Content-Type": "application/json", "User-Agent": "sunless-profile"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def describe(event, title_of):
    kind, payload = event["type"], event.get("payload") or {}
    if kind == "PullRequestEvent":
        number = (payload.get("pull_request") or {}).get("number") or payload.get("number")
        action = payload.get("action", "")
        if action == "closed" and (payload.get("pull_request") or {}).get("merged"):
            action = "merged"
        if action not in ("opened", "merged", "closed", "reopened") or not number:
            return None
        title = title_of(event["repo"]["name"], number)
        return f"{action} #{number}" + (f"  {title}" if title else "")
    if kind == "PushEvent":
        ref = payload.get("ref", "").removeprefix("refs/heads/")
        return f"pushed to {ref}" if ref else None
    if kind == "CreateEvent" and payload.get("ref_type") == "repository":
        return "created the repository"
    if kind == "PublicEvent":
        return "made the repository public"
    if kind == "ReleaseEvent" and payload.get("action") == "published":
        return "published " + (payload.get("release") or {}).get("tag_name", "a release")
    return None


def fetch(token):
    data = _get("https://api.github.com/graphql", token, {"query": QUERY, "variables": {"login": USER}})
    if data.get("errors"):
        raise ValueError([e["message"] for e in data["errors"]])
    user = data["data"]["user"]
    if user["repositories"]["pageInfo"]["hasNextPage"]:
        raise ValueError("Add pagination before reporting totals")
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    validate_dates(days)

    titles = {}

    def title_of(repo, number):
        if (repo, number) not in titles:
            try:
                titles[(repo, number)] = _get(f"https://api.github.com/repos/{repo}/pulls/{number}", token)["title"]
            except Exception:  # a title is a nicety; the event itself is still real
                titles[(repo, number)] = ""
        return titles[(repo, number)]

    events = _get(f"https://api.github.com/users/{USER}/events/public?per_page=100", token)
    ledger, seen = [], set()
    for event in sorted(events, key=lambda e: e["created_at"], reverse=True):
        if event["repo"]["name"].split("/")[0] != USER:
            continue
        line = describe(event, title_of)
        key = (event["repo"]["name"], line)
        if not line or key in seen:
            continue
        seen.add(key)
        ledger.append([event["created_at"][:10], event["repo"]["name"].split("/", 1)[1], line])
        if len(ledger) == LEDGER:
            break
    return {"end": days[-1][0], "counts": [n for _, n in days], "ledger": ledger,
            "public": sum(not r["isFork"] for r in user["repositories"]["nodes"])}


def clip(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip(" ,;·") + "…"


def render(data, out_dir=None, mobile=False):
    counts, ledger = data["counts"], data.get("ledger", [])
    end = dt.date.fromisoformat(data["end"])
    if not (365 <= len(counts) <= 372 and all(type(n) is int and n >= 0 for n in counts)):
        raise ValueError("Incomplete calendar")
    start = end - dt.timedelta(days=len(counts) - 1)
    if mobile:
        W, H, cx, cy, r0, step, lab = 720, 1560, 360, 640, 112, 29, 16
    else:
        W, H, cx, cy, r0, step, lab = 1280, 720, 372, 372, 118, 27, 11
    n_days, peak = len(counts), max(counts) or 1
    r_out = r0 + 6 * step

    def pos(i):
        day = start + dt.timedelta(days=i)
        return P(cx, cy, r0 + day.weekday() * step, -90 + i * 360 / n_days)

    dust, stars, path, months = [], [], [], []
    for i, n in enumerate(counts):
        x, y = pos(i)
        if n:
            r = 1.6 + 4.4 * math.sqrt(n / peak)
            stars.append((n, i, f'<circle class="st" cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}"/>'))
            path.append(f"{x:.1f} {y:.1f}")
        else:
            dust.append(f"M{x:.1f} {y:.1f}h.01")
        day = start + dt.timedelta(days=i)
        if day.day == 1 and (not mobile or day.month % 2 == 1):
            a = -90 + i * 360 / n_days
            months.append("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, r_out + 12, a), *P(cx, cy, r_out + 20, a)))
            tx, ty = P(cx, cy, r_out + 36, a)
            months.append(("t", round(tx, 1), round(ty + lab / 3, 1), day.strftime("%b").upper()))
    brightest = {i for _, i, _ in sorted(stars, reverse=True)[:9]}
    star_svg = "".join(
        (f'<g class="tw" style="animation-delay:{(k * 1.7) % 7:.1f}s">{svg}</g>' if i in brightest else svg)
        for k, (_, i, svg) in enumerate(sorted(stars, key=lambda t: t[1])))
    ticks = "".join(m for m in months if isinstance(m, str))
    labels = "".join(text(x, y, s, lab, "g", 2, "middle") for _, x, y, s in (m for m in months if not isinstance(m, str)))
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r0 + k * step}" fill="none" stroke="{CHAR}" stroke-width=".6"/>' for k in range(7))
    end_a = -90 + (n_days - 1) * 360 / n_days
    now = '<path class="now" d="M{:.1f} {:.1f}L{:.1f} {:.1f}" stroke="{}" stroke-dasharray="2 4"/>'.format(
        *P(cx, cy, r0 - 14, end_a), *P(cx, cy, r_out + 14, end_a), SILVER)
    sl, scss = seal(cx, cy, r0 * .62, "a", inscription=False, horizon=1.35, weight=.8)
    halo = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*P(cx, cy, r_out + 52, k * 360 / 104), *P(cx, cy, r_out + (58 if k % 8 == 0 else 55), k * 360 / 104)) for k in range(104))
    total, active = sum(counts), sum(n > 0 for n in counts)
    css = (SEAL_CSS + scss + f'.st{{fill:{WHITE}}}.tw{{animation:tw 7s ease-in-out infinite}}@keyframes tw{{50%{{opacity:.25}}}}'
           '.now{animation:now 2.4s ease-in-out infinite}@keyframes now{50%{opacity:.15}}'
           f'.hl{{transform-origin:{cx}px {cy}px;animation:sr 600s linear infinite}}')
    rows = []
    if mobile:
        head = (text(48, 96, "V  —  THE CHRONICLE", 20, "g", 5) + text(48, 150, "PUBLIC ACTIVITY", 38, "w", 7)
                + text(48, 192, f"{start:%d %b %Y} — {end:%d %b %Y}", 20, "", 1))
        figs = (figure(232, 1060, f"{total:,}", "contributions", 50, 18) + figure(452, 1060, str(active), "active days", 50, 18)
                + figure(672, 1060, str(data["public"]), "public repos", 50, 18))
        ry = 1180
        rows.append(text(48, ry, "LATEST PUBLIC EVENTS", 17, "g", 4))
        for k, (date, repo, line) in enumerate(ledger):
            y = ry + 52 + k * 68
            rows.append(text(48, y, date, 17, "g", 1) + text(210, y, repo, 19, "w", 1) + text(48, y + 30, clip(line, 50), 19, "", 0))
        if not ledger:
            rows.append(text(48, ry + 52, "No public events in the last 90 days.", 19, "g"))
        src = text(672, H - 44, "GitHub API · refreshed daily", 15, "g", 1, "end")
    else:
        tx = 760
        head = (text(tx, 128, "V  —  THE CHRONICLE", 13, "g", 5) + text(tx, 172, "PUBLIC ACTIVITY", 30, "w", 9)
                + text(tx, 204, f"{start:%d %b %Y}  —  {end:%d %b %Y}", 14, "", 1))
        figs = (figure(tx + 150, 300, f"{total:,}", "contributions", 46, 11) + figure(tx + 300, 300, str(active), "active days", 46, 11)
                + figure(1216, 300, str(data["public"]), "public repos", 46, 11))
        rows.append(text(tx, 392, "LATEST PUBLIC EVENTS", 11, "g", 4))
        for k, (date, repo, line) in enumerate(ledger):
            y = 428 + k * 46
            rows.append(text(tx, y, date, 11, "g", 1) + text(tx + 96, y, repo, 12, "w", 1) + text(tx, y + 19, clip(line, 60), 12, "", 0))
        if not ledger:
            rows.append(text(tx, 428, "No public events in the last 90 days.", 12, "g"))
        src = text(tx, H - 40, "One point per day, one ring per weekday. Source: GitHub API, daily.", 11, "g", 1)
    body = (style(css) + crops(W, H) + head + rings
            + f'<path d="{"".join(dust)}" stroke="{GREY}" stroke-width="1.6" stroke-linecap="round"/>'
            + (f'<path d="M{"L".join(path)}" fill="none" stroke="{SILVER}" stroke-width=".5" stroke-opacity=".45"/>' if len(path) > 1 else "")
            + star_svg + now + sl + f'<g class="hl"><path d="{halo}" stroke="{GREY}"/></g>'
            + f'<path d="{ticks}" stroke="{GREY}"/>' + labels + figs + "".join(rows) + src)
    save("vii-chronicle.svg", W, H, f"Public GitHub activity through {end}",
         f"{total} contributions on {active} days between {start} and {end}. Each day is a point on one of seven "
         "rings, one ring per weekday; active days are stars joined in order. "
         + ("Latest public events: " + "; ".join(f"{d} {r} {l}" for d, r, l in ledger) if ledger else ""),
         body, out=out_dir, mobile=mobile)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--from":
        snapshot = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    else:
        snapshot = fetch(os.environ["GH_TOKEN"])
        (ROOT / "data" / "activity.json").write_text(json.dumps(snapshot, indent=1) + "\n", encoding="utf-8")
    render(snapshot)
    render(snapshot, mobile=True)
    ElementTree.parse(ROOT / "plates" / "vii-chronicle.svg")
    ElementTree.parse(ROOT / "plates" / "m" / "vii-chronicle.svg")
    print(f"activity through {snapshot['end']}: {sum(snapshot['counts'])} contributions, {len(snapshot['ledger'])} events")
