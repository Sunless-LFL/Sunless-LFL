"""Render an activity ribbon from GitHub's own calendar. No third-party services."""
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path
from xml.etree import ElementTree

QUERY = """
query {
  user(login:"Sunless-LFL") {
    repositories(first:100, privacy:PUBLIC, ownerAffiliations:[OWNER]) {
      pageInfo { hasNextPage }
      nodes {
        name isFork isArchived stargazerCount pushedAt
        defaultBranchRef { target { ... on Commit {
          statusCheckRollup { state }
        } } }
      }
    }
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""
PROJECTS = {
    "nullbyte": "Validate a new log fixture and both CLI entry points",
    "win32-process-monitor.": "Resolve the Windows security hold before release",
    "FitCoach-Android": "Review emulator captures after catalogue changes",
    "carpooling": "Exercise competing reservations against the database",
    "ReConan": "Keep attribution and contribution links current",
}


def validate_dates(days):
    """Do not place events on the wrong day when a response is incomplete."""
    if not days:
        raise ValueError("Missing calendar")
    first = dt.date.fromisoformat(days[0][0])
    for index, (date, _) in enumerate(days):
        if dt.date.fromisoformat(date) != first + dt.timedelta(days=index):
            raise ValueError("Calendar gap or duplicate")


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": QUERY}).encode(),
        {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise ValueError([e["message"] for e in data["errors"]])
    user = data["data"]["user"]
    if user["repositories"]["pageInfo"]["hasNextPage"]:
        raise ValueError("Add pagination before reporting totals")
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(day["date"], day["contributionCount"]) for w in weeks for day in w["contributionDays"]]
    validate_dates(days)
    repos = {}
    for repo in user["repositories"]["nodes"]:
        if repo["name"] in PROJECTS:
            target = (repo["defaultBranchRef"] or {}).get("target") or {}
            state = (target.get("statusCheckRollup") or {}).get("state", "No check")
            repos[repo["name"]] = [repo["pushedAt"][:10], state]
    owned = [r for r in user["repositories"]["nodes"] if not r["isFork"]]
    return dict(end=days[-1][0], counts=[n for _, n in days], repos=repos,
                projects=len(owned), stars=sum(r["stargazerCount"] for r in owned))


def render(data):
    counts = data["counts"]
    end = dt.date.fromisoformat(data["end"])
    if not (365 <= len(counts) <= 372 and all(type(n) is int and n >= 0 for n in counts)):
        raise ValueError("Incomplete calendar")
    start = end - dt.timedelta(days=len(counts)-1)
    offset = (start.weekday()+1) % 7
    columns = (offset + len(counts) + 6) // 7
    step = 970 / columns
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 352">',
             '<title>GitHub activity through ' + str(end) + '</title>',
             '<style>@media(prefers-reduced-motion:reduce){.motion{display:none}}</style>',
             '<rect width="1040" height="352" rx="24" fill="#0d0a18"/>',
             '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#f2edff">']
    metrics = [(sum(counts), "Contributions"), (sum(n > 0 for n in counts), "Active days"),
               (data["projects"], "Public non-forks"), (data["stars"], "Stars on non-forks")]
    for index, (value, label) in enumerate(metrics):
        x = 38 + 244 * index
        parts.append(f'<text x="{x}" y="58" font-size="38" font-weight="700"><animate class="motion" attributeName="opacity" values=".75;1" dur="1.2s" repeatCount="1"/>{value:,}</text>'
                     f'<text x="{x}" y="87" font-size="19" fill="#bcaedb">{label}</text>')
    route = []
    for col in range(columns):
        for pos in range(7):
            row = pos if col % 2 == 0 else 6 - pos
            idx = 7 * col + row - offset
            if idx < 0 or idx >= len(counts):
                continue
            n = counts[idx]
            x, y = 36 + step * col, 121 + 19 * row
            color = ["#231b35", "#55348f", "#8452dc", "#ad7bff", "#e3ceff"][sum(n >= t for t in (1,3,6,12))]
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="14" height="14" rx="4" fill="{color}"/>')
            route.append(f'{x+7:.1f},{y+7}')
    parts.append(f'<path class="motion" d="M{" L".join(route)}" pathLength="1000" fill="none" '
                 'stroke="#65ffe6" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" '
                 'stroke-dasharray="24 1000" opacity=".93">'
                 '<animate attributeName="stroke-dashoffset" from="24" to="-1000" dur="32s" repeatCount="indefinite"/></path>')
    parts.append(f'<text x="36" y="306" font-size="19">{start}   /   {end}</text>'
                 '<text x="1000" y="306" text-anchor="end" fill="#c7b5ed" font-size="19">Daily contributions    0 · 1+ · 3+ · 6+ · 12+</text></g></svg>')
    svg = "".join(parts)
    ElementTree.fromstring(svg)
    Path("assets").mkdir(exist_ok=True)
    Path("assets/activity.svg").write_text(svg, encoding="utf8")
    table = [f"# Repository health · {end}", "",
             "Public GitHub data. Last push covers any branch. Checks refer to the default branch tip. No check means unknown.", "",
             "| Repository | Last push | Checks | Next review |", "|---|---|---|---|"]
    for name, action in PROJECTS.items():
        if name in data["repos"]:
            pushed, state = data["repos"][name]
            table.append(f"| [{name}](https://github.com/Sunless-LFL/{name}) | {pushed} | {state} | {action} |")
    table.extend(["", "## Calendar summary", "",
                  f"From {start} through {end}, GitHub reported **{sum(counts):,} contributions** "
                  f"across **{sum(n > 0 for n in counts)} active days**. "
                  f"Public non-fork repositories total {data['projects']} with {data['stars']} stars.",
                  "", "[Maintenance plan](ROADMAP.md) · Review open PRs, dependency alerts and release holds before starting a new build."])
    Path("HEALTH.md").write_text("\n".join(table)+"\n", encoding="utf8")


if __name__ == "__main__":
    snapshot = fetch()
    render(snapshot)
    print("PUBLIC_SNAPSHOT=" + json.dumps(snapshot, separators=(",", ":")))
