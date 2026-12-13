"""Plate V: public activity, drawn from GitHub's own API. No third-party services.

    GH_TOKEN=... python scripts/activity.py           # fetch and render
    python scripts/activity.py --from data/activity.json   # render a saved snapshot

Writes plates/v-activity.svg and data/activity.json. The calendar is a
seismogram: one needle per day, length proportional to the square root of
that day's contributions. Below it, the latest public events.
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
from plates import CHAR, GREY, SILVER, WHITE, crops, figure, save, text  # noqa: E402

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
        W, H, x0, x1, base, amp, mon, row_h, lab = 720, 1060, 48, 672, 400, 80, 13, 66, 16
    else:
        W, H, x0, x1, base, amp, mon, row_h, lab = 1280, 600, 64, 1216, 250, 75, 10, 22, 12
    step = (x1 - x0) / (len(counts) - 1)
    peak = max(counts) or 1
    needles, ticks, days = [], [], []
    for i, n in enumerate(counts):
        x = x0 + i * step
        days.append(f"M{x:.2f} {base - 2}v4")
        if n:
            h = 9 + amp * math.sqrt(n / peak)
            needles.append(f'<path class="nd" d="M{x:.2f} {base - h:.1f}V{base + h:.1f}"/>')
        day = start + dt.timedelta(days=i)
        if day.day == 1 and (not mobile or day.month % 2 == 1):
            ticks.append(f"M{x:.2f} {base + 96}v8")
            needles.append(text(round(x + 4, 2), base + 113 + (mon - 10), day.strftime("%b").upper(), mon, "g", 2))
    total, active = sum(counts), sum(n > 0 for n in counts)
    rule_y = base + 154
    rows_y = rule_y + (58 if not mobile else 80)
    rows = []
    for i, (date, repo, line) in enumerate(ledger):
        y = rows_y + i * row_h
        if mobile:
            rows.append(text(x0, y, date, 15, "g") + text(x0 + 130, y, repo, 15, "w")
                        + text(x0, y + 26, clip(line, 56), 16))
        else:
            rows.append(text(64, y, date, 12, "g") + text(180, y, repo, 12, "w") + text(430, y, clip(line, 92), 12))
    if not rows:
        rows.append(text(x0, rows_y, "No public events in the last 90 days.", lab, "g"))
    anim = ('<style>.nd{stroke:' + WHITE + ';stroke-width:1.2}'
            '.now{animation:now 2.4s ease-in-out infinite}@keyframes now{50%{opacity:.15}}</style>')
    if mobile:
        head = (text(x0, 76, "V", 16, "g", 3) + text(x0 + 32, 76, "PUBLIC ACTIVITY", 28, "w", 6)
                + text(x0 + 32, 112, f"{start:%d %b %Y} — {end:%d %b %Y}", 18)
                + figure(232, 210, f"{total:,}", "contributions", 46, 15)
                + figure(452, 210, str(active), "active days", 46, 15)
                + figure(672, 210, str(data["public"]), "public repos", 46, 15))
    else:
        head = (text(64, 72, "V", 12, "g", 3) + text(92, 72, "PUBLIC ACTIVITY", 22, "w", 7)
                + text(92, 102, f"{start:%d %b %Y}  —  {end:%d %b %Y}", 13)
                + figure(860, 82, f"{total:,}", "contributions")
                + figure(1030, 82, str(active), "active days")
                + figure(1216, 82, str(data["public"]), "public repositories"))
    body = (anim + crops(W, H) + head
            + f'<path d="M{x0} {base}H{x1}{"".join(days)}" stroke="{CHAR}"/>'
            + "".join(needles)
            + f'<path class="now" d="M{x1 + 0.5} {base - 96}V{base + 96}" stroke="{SILVER}" stroke-dasharray="2 4"/>'
            + f'<path d="{"".join(ticks)}" stroke="{GREY}"/>'
            + f'<path d="M{x0} {rule_y}H{x1}" stroke="{CHAR}"/>'
            + text(x0, rule_y + (26 if not mobile else 36), "LATEST PUBLIC EVENTS", 10 if not mobile else 14, "g", 3)
            + "".join(rows)
            + text(x1, H - (24 if not mobile else 36), "source: GitHub API · refreshed daily", 10 if not mobile else 14, "g", 1, "end"))
    save("v-activity.svg", W, H, f"Public GitHub activity through {end}",
         f"{total} contributions on {active} days between {start} and {end}, one needle per day. "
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
    ElementTree.parse(ROOT / "plates" / "v-activity.svg")
    ElementTree.parse(ROOT / "plates" / "m" / "v-activity.svg")
    print(f"activity through {snapshot['end']}: {sum(snapshot['counts'])} contributions, {len(snapshot['ledger'])} events")
