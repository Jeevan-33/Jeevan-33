"""Generate profile SVGs (stats card + animated F1 race track) from the GitHub GraphQL API."""
import datetime as dt, html, json, math, os, urllib.request

USER = os.environ.get("GH_USER", "Jeevan-33")
TOKEN = os.environ["GH_TOKEN"]
QUERY = """query($u:String!){user(login:$u){
 followers{totalCount}
 publicRepos: repositories(ownerAffiliations:OWNER, privacy:PUBLIC){totalCount}
 repositories(ownerAffiliations:OWNER, isFork:false, first:100){nodes{stargazerCount
  languages(first:10, orderBy:{field:SIZE, direction:DESC}){edges{size node{name color}}}}}
 contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
    headers={"Authorization": f"bearer {TOKEN}", "User-Agent": "profile-graph"},
)
u = json.load(urllib.request.urlopen(req))["data"]["user"]
cc = u["contributionsCollection"]
cal = cc["contributionCalendar"]
today = dt.date.today().isoformat()
days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
days = [d for d in days if d[0] <= today]

longest = cur = 0
for _, c in days:
    cur = cur + 1 if c else 0
    longest = max(longest, cur)
cur = 0
for d, c in reversed(days):
    if c:
        cur += 1
    elif cur or d != today:
        break

FONT = 'font-family="Segoe UI,Arial,sans-serif"'

# ---------- animated F1 race track ----------
last = days[-30:]
recent = sum(c for _, c in last)
lap = max(11.0, 22.0 - recent * 0.25)        # more activity -> faster laps
kmh = min(350, 120 + recent * 6)

# closed circuit: straights joined by rounded corners, as (x, y, corner size)
CORNERS = [(90, 530, 70), (70, 405, 45), (200, 345, 55), (85, 230, 55), (180, 150, 65), (375, 160, 80),
           (430, 295, 60), (545, 295, 55), (600, 150, 70), (800, 150, 80), (845, 290, 60), (690, 345, 40),
           (715, 425, 40), (840, 455, 35), (795, 530, 50)]
START = (450, 530)


def toward(a, b, dist):
    f = dist / (math.dist(a, b) or 1)
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def line(a, b):
    return (a, toward(a, b, math.dist(a, b) / 3), toward(b, a, math.dist(a, b) / 3), b)


SEGS, BENDS, here = [], [], START
for i, (x, y, r) in enumerate(CORNERS):
    v = (x, y)
    enter = toward(v, CORNERS[i - 1][:2] if i else START, r)
    leave = toward(v, CORNERS[i + 1][:2] if i + 1 < len(CORNERS) else START, r)
    bend = (enter, toward(enter, v, r * .6), toward(leave, v, r * .6), leave)
    SEGS += [line(here, enter), bend]
    BENDS.append(bend)
    here = leave
SEGS.append(line(here, START))


def curve(s):
    return "C" + " ".join(f"{x:.1f},{y:.1f}" for x, y in s[1:])


d = f"M{START[0]},{START[1]} " + " ".join(curve(s) for s in SEGS) + " Z"
kerbs = " ".join(f"M{s[0][0]:.1f},{s[0][1]:.1f} {curve(s)}" for s in BENDS)


def bez(seg, t):
    p0, c1, c2, p1 = seg
    m = 1 - t
    return tuple(m**3 * p0[i] + 3 * m * m * t * c1[i] + 3 * m * t * t * c2[i] + t**3 * p1[i] for i in range(2))


samples = []
for seg in SEGS:
    count = max(1, round(math.dist(seg[0], seg[3]) / 4))
    samples += [bez(seg, k / count) for k in range(count)]
n = len(samples)
step = [math.dist(samples[i], samples[(i + 1) % n]) or 1e-6 for i in range(n)]
cum = [0.0]
for x in step:
    cum.append(cum[-1] + x)
total = cum[-1]

# brake for corners, full throttle on straights
heading = [math.atan2(samples[(i + 1) % n][1] - samples[i][1], samples[(i + 1) % n][0] - samples[i][0]) for i in range(n)]
turn = [abs(math.remainder(heading[(i + 1) % n] - heading[i], math.tau)) / step[i] for i in range(n)]
slow = [sum(turn[(i + k) % n] for k in range(-14, 15)) / 29 for i in range(n)]
clock = [0.0]
for i in range(n):
    clock.append(clock[-1] + step[i] * (1 + 28 * slow[i]))
idx = list(range(0, n, 6)) + [n]
key_times = ";".join(f"{clock[i] / clock[-1]:.4f}" for i in idx)
key_points = ";".join(f"{cum[i] / total:.4f}" for i in idx)


def drive(behind=0.0, rotate=""):
    """animateMotion that follows the circuit, `behind` seconds behind the car."""
    begin = f"-{lap - behind:.2f}s" if behind else "0s"
    return (f'<animateMotion dur="{lap:.1f}s" begin="{begin}" repeatCount="indefinite" calcMode="linear" '
            f'keyTimes="{key_times}" keyPoints="{key_points}" {rotate}path="{d}"/>')


marks = ""
for i, (day, c) in enumerate(last):
    j = next(k for k in range(n) if cum[k + 1] >= total * (i + 0.7) / len(last))
    x, y = samples[j]
    when = clock[j] / clock[-1] * lap
    if c:
        marks += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="#ffd60a" stroke-width="3" opacity="0">'
                  f'<animate attributeName="r" values="9;26;26" keyTimes="0;0.06;1" dur="{lap:.1f}s" begin="{when:.2f}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="opacity" values="1;0;0" keyTimes="0;0.06;1" dur="{lap:.1f}s" begin="{when:.2f}s" repeatCount="indefinite"/></circle>'
                  f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="#ffd60a" stroke="#7a5c00" stroke-width="1.5"/>'
                  f'<text x="{x:.1f}" y="{y+3.5:.1f}" text-anchor="middle" font-size="10" font-weight="800" fill="#1a1300">{c}</text>'
                  f'<title>{day}: {c} contribution(s)</title></g>')
    else:
        marks += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#8b949e" opacity=".6"><title>{day}: none</title></circle>'

# top-down red F1 car, nose pointing +x
car = """<g transform="scale(1.15)">
<ellipse rx="27" ry="13" fill="#000" opacity=".35" cx="-2" cy="3"/>
<path d="M-14,-4L-16,-11M-14,4L-16,11M12,-2L13,-10M12,2L13,10" stroke="#222" stroke-width="1.6"/>
<g fill="#0b0b0b" stroke="#3d444d" stroke-width=".8"><rect x="-22" y="-14" width="12" height="7" rx="2.5"/><rect x="-22" y="7" width="12" height="7" rx="2.5"/>
<rect x="8" y="-13" width="10" height="6" rx="2.5"/><rect x="8" y="7" width="10" height="6" rx="2.5"/></g>
<g fill="#ffd60a"><rect x="-18" y="-14" width="4" height="1.4"/><rect x="-18" y="12.6" width="4" height="1.4"/><rect x="11" y="-13" width="4" height="1.3"/><rect x="11" y="11.7" width="4" height="1.3"/></g>
<rect x="-27" y="-10" width="6" height="20" rx="1.5" fill="#a80000"/><rect x="-23.5" y="-10" width="1.6" height="20" fill="#111"/>
<path d="M-22,-3.5L-14,-7.5L1,-7.5Q7,-6 8,-3L22,-2Q27,0 22,2L8,3Q7,6 1,7.5L-14,7.5L-22,3.5Z" fill="#e10600" stroke="#7d0000" stroke-width=".8"/>
<rect x="22" y="-11" width="5" height="22" rx="1.5" fill="#e10600"/><rect x="25.4" y="-11" width="1.6" height="22" fill="#fff"/>
<path d="M-21,0H-9M9,0H25" stroke="#fff" stroke-width="1.4"/>
<ellipse cx="0" cy="0" rx="7" ry="3.6" fill="#141414"/><circle cx="-1" cy="0" r="2.7" fill="#ffd60a"/>
<path d="M-7,-3.6Q7,-4.6 7,0Q7,4.6 -7,3.6M7,0H11" fill="none" stroke="#2b2b2b" stroke-width="1.5"/>
<text x="-14" y="2.6" text-anchor="middle" font-size="7" font-weight="800" font-style="italic" fill="#fff">33</text></g>"""
trail = "".join(
    f'<circle r="{4.5 - k * .6:.1f}" fill="#ff6b5e" opacity="{.55 - k * .09:.2f}">{drive(.09 + k * .07)}</circle>'
    for k in range(6))

hud = [(cal["totalContributions"], "POINTS (YEAR)"), (cur, "DAY STREAK"), (longest, "BEST STREAK"),
       (f"{kmh}", "TOP KM/H"), (f"{lap:.1f}s", "LAP TIME")]
hud_svg = "".join(
    f'<rect x="{24+i*173}" y="54" width="160" height="50" rx="10" fill="#161b22" stroke="#30363d"/>'
    f'<rect x="{24+i*173}" y="66" width="3" height="26" fill="#e10600"/>'
    f'<text x="{104+i*173}" y="80" text-anchor="middle" font-size="22" font-weight="800" fill="#fff">{v}</text>'
    f'<text x="{104+i*173}" y="96" text-anchor="middle" font-size="9" letter-spacing="1.5" fill="#8b949e">{l}</text>'
    for i, (v, l) in enumerate(hud))
lights = "".join(
    f'<circle cx="{758+i*26}" cy="30" r="8" fill="#e10600" opacity=".18">'
    f'<animate attributeName="opacity" calcMode="discrete" values=".18;1;.18" keyTimes="0;{.1+i*.12:.2f};0.8" dur="5s" repeatCount="indefinite"/></circle>'
    for i in range(5))
sx, sy = START
flag = "".join(f'<rect x="{sx-6+c*6}" y="{sy-18+r*6}" width="6" height="6" fill="{"#fff" if (r+c) % 2 else "#111"}"/>'
               for r in range(6) for c in range(2))
W, H = 900, 610
with open("assets/race-track.svg", "w", encoding="utf-8") as f:
    f.write(f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {FONT}>
<rect width="{W}" height="{H}" rx="14" fill="#0d1117" stroke="#30363d"/>
<text x="24" y="36" font-size="20" font-weight="800" font-style="italic" letter-spacing="1" fill="#fff">JEEVAN <tspan fill="#e10600">GRAND PRIX</tspan></text>{lights}{hud_svg}
<g fill="none" stroke-linejoin="round">
<path d="{kerbs}" stroke="#f0f3f6" stroke-width="36"/>
<path d="{kerbs}" stroke="#e10600" stroke-width="36" stroke-dasharray="8 8"/>
<path d="{d}" stroke="#8b949e" stroke-width="30"/>
<path d="{d}" stroke="#262c36" stroke-width="27"/></g>
{flag}{marks}{trail}
<g>{drive(rotate='rotate="auto" ')}{car}</g>
<g font-size="11" fill="#8b949e"><circle cx="31" cy="584" r="6" fill="#ffd60a"/><text x="44" y="588">commit day (number = contributions)</text>
<circle cx="276" cy="584" r="3" fill="#8b949e"/><text x="288" y="588">rest day</text>
<text x="876" y="588" text-anchor="end">last 30 days · more commits, faster laps · updated {today}</text></g></svg>""")

# ---------- stats card ----------
repos = u["repositories"]["nodes"]
stars = sum(r["stargazerCount"] for r in repos)
langs = {}
for r in repos:
    for e in r["languages"]["edges"]:
        n = e["node"]
        langs.setdefault(n["name"], [0, n["color"] or "#8b949e"])[0] += e["size"]
tot = sum(v[0] for v in langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:6]
rows = [("Public repos", u["publicRepos"]["totalCount"]), ("Followers", u["followers"]["totalCount"]),
        ("Stars earned", stars), ("Contributions (year)", cal["totalContributions"]), ("Commits (year)", cc["totalCommitContributions"]),
        ("Pull requests", cc["totalPullRequestContributions"]), ("Issues", cc["totalIssueContributions"])]
left = "".join(
    f'<text x="30" y="{80+i*28}" fill="#c9d1d9">{k}</text>'
    f'<text x="270" y="{80+i*28}" text-anchor="end" font-weight="700" fill="#2f81f7">{v}</text>'
    for i, (k, v) in enumerate(rows))
x, bar = 360, ""
for n, (s, c) in top:
    w = 410 * s / tot
    bar += f'<rect x="{x:.1f}" y="62" width="{w:.1f}" height="8" fill="{c}"/>'
    x += w
leg = "".join(
    f'<circle cx="{360+(i%2)*210}" cy="{98+(i//2)*26}" r="5" fill="{c}"/>'
    f'<text x="{372+(i%2)*210}" y="{102+(i//2)*26}" fill="#c9d1d9">{html.escape(n)} {s/tot*100:.1f}%</text>'
    for i, (n, (s, c)) in enumerate(top))
with open("assets/github-stats.svg", "w", encoding="utf-8") as f:
    f.write(f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="285" viewBox="0 0 800 285" {FONT} font-size="13">
<rect width="800" height="285" rx="8" fill="#0d1117" stroke="#21262d"/>
<text x="30" y="40" font-size="17" font-weight="600" fill="#2f81f7">{USER}'s GitHub Stats</text>
<text x="360" y="40" font-size="17" font-weight="600" fill="#2f81f7">Most Used Languages</text>
{left}<rect x="360" y="62" width="410" height="8" rx="4" fill="#21262d"/>{bar}{leg}
<text x="770" y="272" text-anchor="end" font-size="10" fill="#6e7681">updated {today}</text></svg>""")
print("ok", rows, cur, longest)
