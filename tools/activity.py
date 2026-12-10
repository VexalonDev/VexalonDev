"""Draws the contribution card (dist/activity.svg) from GitHub's own contribution calendar.

Runs in the "profile activity" workflow every day. Standard library only.
Locally:  GITHUB_TOKEN=$(gh auth token) python tools/activity.py VexalonDev dist/activity.svg
"""
import json
import os
import sys
import urllib.request
from datetime import date

INK, TILE, LINE = "#07090e", "#111522", "#1b2233"
ROYAL, AZURE, WHITE, MUTED, DIM = "#0328c5", "#1f7fff", "#f4f6fb", "#8a93a8", "#4d566b"
LEVELS = ["#121726", "#0a2a8f", "#0328c5", "#1f7fff", "#9cc4ff"]
SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', 'JetBrains Mono', 'SFMono-Regular', Consolas, Menlo, monospace"

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
  totalContributions weeks { contributionDays { date contributionCount weekday } } } } } }"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def stats(days):
    today = date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    for i, d in enumerate(reversed(days)):
        if d["contributionCount"]:
            current += 1
        elif i == 0:  # today without commits yet does not break the streak
            continue
        else:
            break
    best = max(days, key=lambda d: d["contributionCount"]) if days else None
    return current, longest, best


def level(c, peak):
    if c == 0:
        return 0
    return min(4, 1 + int(3 * c / max(peak, 1)))


def render(cal, login):
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    peak = max((d["contributionCount"] for d in days), default=0)
    current, longest, best = stats(days)
    W, H = 1200, 340
    cell, gap = 12, 4
    gx, gy = 1200 - 44 - len(weeks) * (cell + gap) + gap, 128

    cells, months, last_month = "", "", None
    for wi, w in enumerate(weeks):
        x = gx + wi * (cell + gap)
        first = w["contributionDays"][0]["date"]
        m = int(first[5:7])
        if m != last_month and w["contributionDays"][0]["date"][8:10] <= "07":
            months += (f'<text x="{x}" y="{gy - 14}" font-family="{MONO}" font-size="12" fill="{DIM}">'
                       f'{["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][m - 1]}</text>')
            last_month = m
        for d in w["contributionDays"]:
            y = gy + d["weekday"] * (cell + gap)
            c = d["contributionCount"]
            cells += (f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{LEVELS[level(c, peak)]}">'
                      f'<title>{c} on {d["date"]}</title></rect>')
    for i, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        months += (f'<text x="{gx - 12}" y="{gy + i * (cell + gap) + 11}" text-anchor="end" font-family="{MONO}" '
                   f'font-size="11" fill="{DIM}">{lab}</text>')

    def stat(y, value, label):
        return (f'<text x="44" y="{y}" font-family="{SANS}" font-size="34" font-weight="800" fill="{WHITE}">{value}</text>'
                f'<text x="44" y="{y + 22}" font-family="{MONO}" font-size="12" letter-spacing="1.5" fill="{MUTED}">{label}</text>')

    best_txt = f'{best["contributionCount"]}' if best and best["contributionCount"] else "0"
    legend = "".join(f'<rect x="{W - 80 - (5 - i) * 18 + 4}" y="{H - 40}" width="14" height="14" rx="3.5" fill="{c}"/>'
                     for i, c in enumerate(LEVELS))
    # a light sweep across the grid, once every few seconds
    sweep = (f'<rect x="{gx - 120}" y="{gy - 4}" width="120" height="{7 * (cell + gap) + 4}" fill="url(#sweep)">'
             f'<animate attributeName="x" values="{gx - 120};{W - 40}" dur="6s" repeatCount="indefinite"/></rect>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{login}: {cal['totalContributions']} contributions in the last year, current streak {current} days, longest streak {longest} days.">
<defs>
  <radialGradient id="glow" cx="0" cy="0" r="0.7"><stop offset="0" stop-color="{ROYAL}" stop-opacity="0.35"/><stop offset="1" stop-color="{ROYAL}" stop-opacity="0"/></radialGradient>
  <linearGradient id="sweep" x1="0" x2="1"><stop offset="0" stop-color="{AZURE}" stop-opacity="0"/><stop offset="0.5" stop-color="{AZURE}" stop-opacity="0.14"/><stop offset="1" stop-color="{AZURE}" stop-opacity="0"/></linearGradient>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{INK}"/><rect width="{W}" height="{H}" fill="url(#glow)"/></g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{LINE}"/>
<text x="44" y="56" font-family="{SANS}" font-size="22" font-weight="800" fill="{WHITE}">Contribution Activity</text>
{stat(124, f"{cal['totalContributions']:,}", "LAST 12 MONTHS")}
{stat(194, current, "CURRENT STREAK")}
{stat(264, longest, "LONGEST STREAK")}
<text x="{W - 40}" y="56" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">best day · <tspan fill="{AZURE}">{best_txt}</tspan> · updated {date.today().isoformat()}</text>
<rect x="250" y="92" width="1" height="{H - 132}" fill="{LINE}"/>
{months}{cells}
<clipPath id="gridclip"><rect x="{gx}" y="{gy}" width="{len(weeks) * (cell + gap)}" height="{7 * (cell + gap)}"/></clipPath>
<g clip-path="url(#gridclip)">{sweep}</g>
<text x="{W - 80 - 5 * 18 - 4}" y="{H - 28}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{DIM}">less</text>{legend}
<text x="{W - 72}" y="{H - 28}" font-family="{MONO}" font-size="11" fill="{DIM}">more</text>
</svg>
"""


def main():
    login, out = sys.argv[1], sys.argv[2]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("set GITHUB_TOKEN")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(fetch(login, token), login))
    print("wrote", out)


if __name__ == "__main__":
    main()
