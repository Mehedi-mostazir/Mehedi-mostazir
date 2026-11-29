import os
import json
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "mehedi-mostazir")
TOKEN = os.environ["GITHUB_TOKEN"]

now = datetime.now(timezone.utc)
start = now - timedelta(days=59)  # Last 60 days (2 months)

query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
    }
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

payload = json.dumps({
    "query": query,
    "variables": {
        "login": USERNAME,
        "from": start.strftime("%Y-%m-%dT00:00:00Z"),
        "to": now.strftime("%Y-%m-%dT23:59:59Z"),
    }
}).encode("utf-8")

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=payload,
    headers={
        "Authorization": f"bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "github-action-2m-graph"
    }
)

with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode("utf-8"))

user = data["data"]["user"]
cal = user["contributionsCollection"]["contributionCalendar"]
days = [d for w in cal["weeks"] for d in w["contributionDays"]]

total_60d = cal["totalContributions"]
active_days = sum(1 for d in days if d["contributionCount"] > 0)
best_day = max((d["contributionCount"] for d in days), default=0)
public_repos = user["repositories"]["totalCount"]

gx, gy, gw, gh = 275, 48, 395, 118
max_val = max(best_day, 4)
n = max(len(days) - 1, 1)

points = []
for i, d in enumerate(days):
    x = gx + (i / n) * gw
    y = gy + gh - (d["contributionCount"] / max_val) * gh
    points.append((x, y, d["date"]))

line_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y, _ in points)
area_d = f"{line_d} L {gx + gw:.1f},{gy + gh} L {gx},{gy + gh} Z"

month_labels = []
seen_months = set()
for x, _, date_str in points:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    ym = (dt.year, dt.month)
    if ym not in seen_months:
        seen_months.add(ym)
        if x < gx + gw - 35:
            month_labels.append(
                f'<text x="{x:.1f}" y="{gy + gh + 18}" fill="#8b949e" font-size="11">{dt.strftime("%b %Y")}</text>'
            )

mid_val = max_val // 2
svg = f"""<svg width="700" height="205" viewBox="0 0 700 205" xmlns="http://www.w3.org/2000/svg" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#58a6ff" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#58a6ff" stop-opacity="0.02"/>
    </linearGradient>
  </defs>

  <rect x="0.5" y="0.5" width="699" height="204" rx="8" fill="#0d1117" stroke="#30363d"/>

  <text x="24" y="38" fill="#f0f6fc" font-size="17" font-weight="600">{USERNAME}</text>
  <text x="24" y="56" fill="#58a6ff" font-size="11.5" font-weight="500">Last 2 Months Consistency</text>

  <text x="24" y="90" fill="#8b949e" font-size="12.5">Contributions (60d)</text>
  <text x="220" y="90" fill="#f0f6fc" font-size="12.5" font-weight="600" text-anchor="end">{total_60d}</text>

  <text x="24" y="116" fill="#8b949e" font-size="12.5">Active Days</text>
  <text x="220" y="116" fill="#f0f6fc" font-size="12.5" font-weight="600" text-anchor="end">{active_days} / {len(days)}</text>

  <text x="24" y="142" fill="#8b949e" font-size="12.5">Best Day</text>
  <text x="220" y="142" fill="#f0f6fc" font-size="12.5" font-weight="600" text-anchor="end">{best_day} commits</text>

  <text x="24" y="168" fill="#8b949e" font-size="12.5">Public Repos</text>
  <text x="220" y="168" fill="#f0f6fc" font-size="12.5" font-weight="600" text-anchor="end">{public_repos}</text>

  <line x1="242" y1="22" x2="242" y2="183" stroke="#21262d" stroke-width="1"/>

  <text x="670" y="34" fill="#8b949e" font-size="11.5" text-anchor="end">Daily Contributions (Last 60 Days)</text>

  <line x1="{gx}" y1="{gy}" x2="{gx + gw}" y2="{gy}" stroke="#21262d" stroke-dasharray="3,3"/>
  <line x1="{gx}" y1="{gy + gh / 2}" x2="{gx + gw}" y2="{gy + gh / 2}" stroke="#21262d" stroke-dasharray="3,3"/>
  <line x1="{gx}" y1="{gy + gh}" x2="{gx + gw}" y2="{gy + gh}" stroke="#30363d"/>

  <text x="{gx - 8}" y="{gy + 4}" fill="#8b949e" font-size="10.5" text-anchor="end">{max_val}</text>
  <text x="{gx - 8}" y="{gy + gh / 2 + 4}" fill="#8b949e" font-size="10.5" text-anchor="end">{mid_val}</text>
  <text x="{gx - 8}" y="{gy + gh + 4}" fill="#8b949e" font-size="10.5" text-anchor="end">0</text>

  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="#58a6ff" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>

  {"".join(month_labels)}
</svg>
"""

os.makedirs("assets", exist_ok=True)
with open("assets/contrib-2m.svg", "w", encoding="utf-8") as f:
    f.write(svg)
