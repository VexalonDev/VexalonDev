"""Draws the activity card (dist/activity.svg) from GitHub's own data, in the profile's glass look:
the year's total, streaks and counts, a contribution calendar with a snake that eats it,
and a weekly curve.

Runs in the "profile activity" workflow. Standard library only.
Locally:  GITHUB_TOKEN=$(gh auth token) python tools/activity.py VexalonDev dist/activity.svg
"""
import json
import os
import sys
import urllib.request
from datetime import date

INK, ROYAL, AZURE, ICE = "#05070c", "#0328c5", "#1f7fff", "#9cc4ff"
WHITE, MUTED, DIM = "#f4f6fb", "#8a93a8", "#4d566b"
# empty -> busiest; empty is a faint glass cell
LEVELS = [("#ffffff", 0.06), (ROYAL, 0.75), ("#0d4be8", 1), (AZURE, 1), (ICE, 1)]
SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', 'JetBrains Mono', 'SFMono-Regular', Consolas, Menlo, monospace"
DISPLAY = "Bahnschrift, 'DIN Condensed', 'Roboto Condensed', 'Arial Narrow', 'Helvetica Neue', sans-serif"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

QUERY = """query($login: String!) { user(login: $login) {
  repositories(ownerAffiliations: OWNER, isFork: false, first: 100) { nodes { stargazerCount } }
  contributionsCollection {
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday } } }
  } } }"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def streaks(days):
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
        elif i == 0:  # nothing yet today does not break the streak
            continue
        else:
            break
    return current, longest


def smooth(pts, floor):
    """Catmull-Rom through the points, as cubic Bezier segments; never dips below `floor`."""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c1, c2 = (c1[0], min(c1[1], floor)), (c2[0], min(c2[1], floor))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def render(user, login):
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    current, longest = streaks(days)
    stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])
    total = cal["totalContributions"]
    first, last = days[0]["date"], days[-1]["date"]
    W, H, P = 1200, 600, 36            # card, and the glass panel inset
    X0, X1 = 76, W - 76                 # content edges

    # -- stats
    stats = [(current, "current streak"), (longest, "longest streak"),
             (cc["totalCommitContributions"], "commits"), (stars, "stars")]
    sx, sw = 540, (X1 - 540) / len(stats)
    stat = ""
    for i, (v, lab) in enumerate(stats):
        x = sx + i * sw
        stat += (f'<text x="{x:.0f}" y="168" font-family="{DISPLAY}" font-stretch="condensed" font-size="46" '
                 f'font-weight="700" fill="{WHITE}">{v:,}</text>'
                 f'<text x="{x:.0f}" y="194" font-family="{MONO}" font-size="14" fill="{MUTED}">{lab}</text>')

    # -- calendar
    n = len(weeks)
    pitch = min(20.0, (X1 - X0) / n)
    cell = pitch - 4
    gx = X0 + ((X1 - X0) - n * pitch + 4) / 2
    gy = 270
    peak = max([d["contributionCount"] for d in days] + [1])
    # the snake runs the grid in a zigzag, column by column (one week, top to bottom, then bottom to top),
    # and eats every cell that has contributions; the cells come back when it starts over
    lead, dt = 8, 0.045                       # segments (and lead-in steps), seconds per cell
    steps = lead + n * 7 + lead + 1
    T = steps * dt
    step_of = {}
    for wi in range(n):
        for k, row in enumerate(range(7) if wi % 2 == 0 else range(6, -1, -1)):
            step_of[(wi, row)] = lead + wi * 7 + k
    centre = lambda wi, row: (gx + wi * pitch + cell / 2, gy + row * pitch + cell / 2)
    route = [centre(j - lead, 0) for j in range(lead)]
    route += [centre(wi, row) for wi in range(n) for row in (range(7) if wi % 2 == 0 else range(6, -1, -1))]
    end_row = 6 if (n - 1) % 2 == 0 else 0
    route += [centre(n + j, end_row) for j in range(lead + 1)]
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in route)
    grid, labels, lastm = "", "", None
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            c = d["contributionCount"]
            lvl = 0 if not c else min(4, 1 + int(4 * c / (peak + 1)))
            col, op = LEVELS[lvl]
            eat = ""
            if c:
                t = step_of[(wi, d["weekday"])] * dt / T
                eat = (f'<animate attributeName="fill" values="{col};#ffffff" keyTimes="0;{t:.4f}" calcMode="discrete" '
                       f'dur="{T:.2f}s" repeatCount="indefinite"/><animate attributeName="fill-opacity" values="{op};0.06" '
                       f'keyTimes="0;{t:.4f}" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>')
            grid += (f'<rect x="{gx + wi * pitch:.1f}" y="{gy + d["weekday"] * pitch:.1f}" width="{cell:.1f}" '
                     f'height="{cell:.1f}" rx="4" fill="{col}" fill-opacity="{op}"><title>{c} on {d["date"]}</title>{eat}</rect>')
        m = int(w["contributionDays"][0]["date"][5:7])
        if m != lastm and w["contributionDays"][0]["date"][8:10] <= "07":
            labels += (f'<text x="{gx + wi * pitch:.0f}" y="{gy - 12}" font-family="{MONO}" font-size="13" '
                       f'fill="{DIM}">{MONTHS[m - 1]}</text>')
            lastm = m
    body = ["#cfe1ff", "#b4d0ff", "#99bfff", "#7eaeff", "#639dff", "#488cff", "#2d7bff"]
    snake = ""
    for j in range(lead - 1, -1, -1):  # tail first, head on top
        fill = "#e8f1ff" if j == 0 else body[min(j - 1, len(body) - 1)]
        size = cell if j < lead - 2 else cell - 2 * (j - lead + 3)
        glow = ' filter="url(#headglow)"' if j == 0 else ""
        snake += (f'<rect x="{-size / 2:.1f}" y="{-size / 2:.1f}" width="{size:.1f}" height="{size:.1f}" rx="5" fill="{fill}"'
                  f'{glow} opacity="{1 - j * 0.06:.2f}">'
                  f'<animateMotion path="{path}" dur="{T:.2f}s" begin="{j * dt:.3f}s" repeatCount="indefinite"/></rect>')

    # -- weekly curve
    wk = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    cy0, ch = 444, 82
    top = max(wk + [1])
    pts = [(gx + i * pitch + cell / 2, cy0 + ch - ch * v / top) for i, v in enumerate(wk)]
    line = smooth(pts, cy0 + ch)
    area = line + f" L{pts[-1][0]:.1f},{cy0 + ch} L{pts[0][0]:.1f},{cy0 + ch} Z"
    lx, ly = pts[-1]

    legend = "".join(f'<rect x="{X1 - 5 * 20 + i * 20 - 4:.0f}" y="58" width="16" height="16" rx="4" fill="{c}" '
                     f'fill-opacity="{o}"/>' for i, (c, o) in enumerate(LEVELS))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{login}: {total} contributions from {first} to {last}. Current streak {current} days, longest {longest}. {cc['totalCommitContributions']} commits, {cc['totalPullRequestContributions']} pull requests, {stars} stars.">
<defs>
  <filter id="frost" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="26"/></filter>
  <radialGradient id="orbA" cx="0.38" cy="0.32" r="0.7"><stop offset="0" stop-color="#7fb3ff"/><stop offset="0.35" stop-color="{AZURE}"/><stop offset="1" stop-color="{ROYAL}"/></radialGradient>
  <radialGradient id="orbB" cx="0.35" cy="0.3" r="0.75"><stop offset="0" stop-color="#2f6bff"/><stop offset="1" stop-color="#03136b"/></radialGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.42"/><stop offset="0.35" stop-color="#fff" stop-opacity="0.08"/><stop offset="0.75" stop-color="#fff" stop-opacity="0.05"/><stop offset="1" stop-color="#fff" stop-opacity="0.22"/></linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.10"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.025"/><stop offset="1" stop-color="#fff" stop-opacity="0.04"/></linearGradient>
  <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{AZURE}" stop-opacity="0.45"/><stop offset="1" stop-color="{AZURE}" stop-opacity="0"/></linearGradient>
  <filter id="headglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <g id="scene"><rect width="{W}" height="{H}" fill="{INK}"/>
    <circle cx="1080" cy="80" r="150" fill="url(#orbA)"/>
    <circle cx="140" cy="560" r="170" fill="url(#orbB)"/>
    <circle cx="640" cy="600" r="80" fill="url(#orbA)" opacity="0.8"/>
  </g>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="28"/></clipPath>
  <clipPath id="panel"><rect x="{P}" y="{P}" width="{W - 2 * P}" height="{H - 2 * P}" rx="32"/></clipPath>
  <clipPath id="cal"><rect x="{gx - 8:.0f}" y="{gy - 8}" width="{n * pitch + 12:.0f}" height="{7 * pitch + 12:.0f}"/></clipPath>
</defs>
<g clip-path="url(#card)">
  <use href="#scene" xlink:href="#scene"/>
  <g clip-path="url(#panel)"><use href="#scene" xlink:href="#scene" filter="url(#frost)"/>
    <rect width="{W}" height="{H}" fill="{INK}" fill-opacity="0.55"/><rect x="{P}" y="{P}" width="{W - 2 * P}" height="{H - 2 * P}" fill="url(#sheen)"/></g>
  <rect x="{P + .75}" y="{P + .75}" width="{W - 2 * P - 1.5}" height="{H - 2 * P - 1.5}" rx="32" fill="none" stroke="url(#edge)" stroke-width="1.5"/>
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="27.5" fill="none" stroke="#fff" stroke-opacity="0.07"/>

<text x="{X0}" y="74" font-family="{MONO}" font-size="15" letter-spacing="4" fill="{AZURE}">CONTRIBUTIONS</text>
<text x="{X0}" y="96" font-family="{MONO}" font-size="13" fill="{DIM}">{first} → {last}</text>
<text x="{X1 - 5 * 20 - 14}" y="71" text-anchor="end" font-family="{MONO}" font-size="13" fill="{DIM}">less</text>{legend}
<text x="{X1 + 4}" y="71" font-family="{MONO}" font-size="13" fill="{DIM}">more</text>
<text x="{X0 - 4}" y="196" font-family="{DISPLAY}" font-stretch="condensed" font-size="104" font-weight="700" fill="{WHITE}">{total:,}</text>
<text x="{X0 + 2}" y="218" font-family="{SANS}" font-size="15" fill="{MUTED}">in the last 12 months</text>
<rect x="{sx - 36:.0f}" y="128" width="1" height="72" fill="#fff" fill-opacity="0.1"/>
{stat}
{labels}
<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.2s" dur="0.8s" fill="freeze"/>{grid}</g>
<g clip-path="url(#cal)">{snake}</g>
<path d="{area}" fill="url(#fill)"/>
<path d="{line}" fill="none" stroke="{AZURE}" stroke-width="2.5" stroke-linejoin="round" stroke-dasharray="4000" stroke-dashoffset="4000">
  <animate attributeName="stroke-dashoffset" from="4000" to="0" begin="0.4s" dur="2.4s" fill="freeze"/></path>
<circle cx="{lx:.1f}" cy="{ly:.1f}" r="9" fill="{AZURE}" fill-opacity="0.3"><animate attributeName="r" values="6;13;6" dur="2s" repeatCount="indefinite"/></circle>
<circle cx="{lx:.1f}" cy="{ly:.1f}" r="4.5" fill="{WHITE}"/>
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
