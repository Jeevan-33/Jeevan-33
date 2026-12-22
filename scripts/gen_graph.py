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
lap = max(5.0, 14.0 - recent * 0.25)          # more activity -> faster laps
kmh = min(350, 120 + recent * 6)

SEGS = [  # closed circuit as cubic beziers: (p0, c1, c2, p1)
    ((120, 200), (120, 130), (190, 95), (280, 110)),
    ((280, 110), (370, 125), (410, 200), (490, 150)),
    ((490, 150), (570, 100), (650, 60), (700, 115)),
    ((700, 115), (750, 170), (740, 235), (640, 245)),
    ((640, 245), (540, 255), (300, 245), (220, 245)),
    ((220, 245), (140, 245), (120, 235), (120, 200)),
]
SEGS = [tuple((round(70 + (x - 120) * 1.22), round(100 + (y - 75) * 1.6)) for x, y in seg) for seg in SEGS]
d = f"M{SEGS[0][0][0]},{SEGS[0][0][1]} " + " ".join(
    f"C{a[0]},{a[1]} {b[0]},{b[1]} {c[0]},{c[1]}" for _, a, b, c in SEGS) + " Z"


def bez(seg, t):
    p0, c1, c2, p1 = seg
    m = 1 - t
    return tuple(m**3 * p0[i] + 3 * m * m * t * c1[i] + 3 * m * t * t * c2[i] + t**3 * p1[i] for i in range(2))


samples = [bez(s, k / 60) for s in SEGS for k in range(60)]
cum = [0.0]
for a, b in zip(samples, samples[1:] + samples[:1]):
    cum.append(cum[-1] + ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5)
total = cum[-1]


def at(frac):
    target, i = frac * total, 0
    while i < len(samples) - 1 and cum[i + 1] < target:
        i += 1
    return samples[i]


marks = ""
for i, (day, c) in enumerate(last):
    x, y = at((i + 0.5) / len(last))
    if c:
        marks += (f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#f2c811" stroke="#fff" stroke-width="1.5">'
                  f'<animate attributeName="r" values="6;8;6" dur="1.4s" begin="{(i % 7) * 0.2:.1f}s" repeatCount="indefinite"/></circle>'
                  f'<text x="{x:.1f}" y="{y+3:.1f}" text-anchor="middle" font-size="8" font-weight="700" fill="#0d1117">{c}</text>'
                  f'<title>{day}: {c} contribution(s)</title></g>')
    else:
        marks += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="#484f58"><title>{day}: none</title></circle>'

# top-down red F1 car, nose pointing +x
car = """<g transform="scale(.95)">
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
hud = [(cal["totalContributions"], "POINTS (year)"), (cur, "STREAK"), (longest, "BEST STREAK"),
       (f"{kmh}", "KM/H"), (f"{lap:.1f}s", "LAP TIME")]
hud_svg = "".join(
    f'<rect x="{12+i*178}" y="10" width="164" height="46" rx="8" fill="#161b22" stroke="#30363d"/>'
    f'<text x="{94+i*178}" y="33" text-anchor="middle" font-size="20" font-weight="700" fill="#fff">{v}</text>'
    f'<text x="{94+i*178}" y="48" text-anchor="middle" font-size="9" letter-spacing="1" fill="#8b949e">{l}</text>'
    for i, (v, l) in enumerate(hud))
# trackside fun: grandstand, ferris wheel, pond, trees, pit sign, team radio, sparks and a bug to chase
COLORS = ("#e10600", "#ffd60a", "#2f81f7", "#e6edf3")
crowd = "".join(
    f'<circle cx="{404+c*13}" cy="{108+r*11}" r="4" fill="{COLORS[(c+2*r) % 4]}">'
    f'<animate attributeName="cy" values="{108+r*11};{104+r*11};{108+r*11}" dur="{.6+((c*3+r) % 4)*.15:.2f}s" repeatCount="indefinite"/></circle>'
    for r in range(3) for c in range(10))
stand = ('<rect x="392" y="96" width="141" height="46" rx="5" fill="#161b22" stroke="#30363d"/>'
         '<path d="M388 96L462 80L537 96Z" fill="#e10600"/>' + crowd)
trees = "".join(
    f'<rect x="{x-1.5}" y="{y+r-3}" width="3" height="8" fill="#7d5a3c"/><circle cx="{x}" cy="{y}" r="{r}" fill="#238636"/>'
    f'<circle cx="{x-3}" cy="{y-3}" r="{r/2.5:.1f}" fill="#3fb950"/>'
    for x, y, r in ((150, 232, 12), (176, 244, 8), (336, 262, 9), (770, 292, 11), (752, 312, 7),
                    (28, 118, 10), (48, 100, 7), (868, 318, 11), (862, 345, 7), (300, 96, 9), (598, 84, 8)))
spokes = "".join(f'<path d="M0 0L{52*math.cos(k*math.pi/4):.1f} {52*math.sin(k*math.pi/4):.1f}" stroke="#6e7681"/>'
                 f'<circle cx="{52*math.cos(k*math.pi/4):.1f}" cy="{52*math.sin(k*math.pi/4):.1f}" r="6" fill="{COLORS[k % 4]}"/>'
                 for k in range(8))
wheel = ('<path d="M672 318L694 245L716 318" fill="none" stroke="#8b949e" stroke-width="3"/>'
         f'<g transform="translate(694 245)"><g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="18s" repeatCount="indefinite"/>'
         f'<circle r="52" fill="none" stroke="#6e7681" stroke-width="2"/>{spokes}</g><circle r="5" fill="#e6edf3"/></g>')
pond = ('<ellipse cx="575" cy="312" rx="52" ry="20" fill="#0c2d6b"/>' + "".join(
    f'<path d="M{x} {y}q6 -4 12 0t12 0" fill="none" stroke="#58a6ff"><animate attributeName="opacity" values=".2;1;.2" dur="{t}s" repeatCount="indefinite"/></path>'
    for x, y, t in ((545, 308, 2.2), (580, 318, 3), (566, 302, 2.6))))
drs = ('<rect x="300" y="397" width="200" height="3" fill="#3fb950"/>'
       '<text x="400" y="413" text-anchor="middle" font-size="10" font-weight="700" letter-spacing="2" fill="#3fb950">DRS ZONE</text>')
calls = ["Box, box... just kidding. Keep shipping!", "Bug ahead. You have DRS. Go get it!",
         "Purple sector! That commit was mighty.", "Tyres are fine. Coffee levels are critical."]
radio = "".join(
    f'<text x="152" y="325" font-size="11" fill="#e6edf3" opacity="{int(not i)}">{t}'
    f'<animate attributeName="opacity" calcMode="discrete" values="{";".join(str(int(i == k)) for k in range(len(calls)))}" '
    f'dur="{len(calls)*4}s" repeatCount="indefinite"/></text>' for i, t in enumerate(calls))
waves = "".join(
    f'<rect x="{344+i*6}" y="293" width="3" height="6" fill="#e10600"><animate attributeName="height" values="4;13;4" dur="{.4+i*.12:.2f}s" repeatCount="indefinite"/></rect>'
    for i in range(4))
scenery = (f'{stand}{trees}{wheel}{pond}{drs}'
           f'<rect x="140" y="284" width="242" height="52" rx="8" fill="#161b22" stroke="#30363d"/><rect x="140" y="293" width="3" height="34" fill="#e10600"/>'
           f'<text x="152" y="304" font-size="9" font-weight="700" letter-spacing="1.5" fill="#8b949e">TEAM RADIO</text>{waves}{radio}')


def follow(offset):
    """Same lap as the car, `offset` seconds ahead of it (negative = behind)."""
    return f'<animateMotion dur="{lap:.1f}s" begin="-{offset % lap:.2f}s" repeatCount="indefinite" rotate="auto" path="{d}"/>'


sparks = "".join(
    f'<g>{follow(-.07 - k * .035)}<circle cx="-18" cy="{(-5, 4, -1, 6, -4)[k]}" r="{2.2 - k * .3:.1f}" fill="#ffb000">'
    f'<animate attributeName="opacity" values="1;0;1" dur="{.18 + k * .05:.2f}s" repeatCount="indefinite"/></circle></g>'
    for k in range(5))
bug = (f'<g>{follow(lap * .12)}<path d="M-6,-9L-3,-5M2,-10L1,-5M-6,9L-3,5M2,10L1,5M9,-3L13,-7M9,3L13,7" stroke="#7ee787" stroke-width="1.4"/>'
       f'<ellipse rx="8" ry="6.5" fill="#3fb950" stroke="#0d1117"/><path d="M-8,0H5" stroke="#0d1117"/><circle cx="8" r="4" fill="#238636"/>'
       f'<title>a bug, running for its life</title></g>')
W, H = 900, 450
with open("assets/race-track.svg", "w", encoding="utf-8") as f:
    f.write(f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {FONT}>
<rect width="{W}" height="{H}" rx="12" fill="#0d1117" stroke="#21262d"/>{hud_svg}
<g fill="none" stroke-linejoin="round">
<path d="{d}" stroke="#e6edf3" stroke-width="34"/>
<path d="{d}" stroke="#e10600" stroke-width="34" stroke-dasharray="10 10"/>
<path d="{d}" stroke="#2d333b" stroke-width="27"/>
<path d="{d}" stroke="#fff" stroke-opacity=".25" stroke-width="1.5" stroke-dasharray="8 10"/></g>
{''.join(f'<rect x="{56+c*7}" y="{293+r*7}" width="7" height="7" fill="{"#fff" if (r+c) % 2 else "#111"}"/>' for r in range(2) for c in range(4))}
{scenery}{marks}{bug}{sparks}
<g><animateMotion dur="{lap:.1f}s" repeatCount="indefinite" rotate="auto" path="{d}"/>{car}</g>
<g font-size="10" fill="#8b949e"><circle cx="30" cy="432" r="5" fill="#f2c811"/><text x="40" y="436">checkpoint with commits (coin)</text>
<circle cx="230" cy="432" r="2.5" fill="#484f58"/><text x="240" y="436">no activity that day</text>
<text x="876" y="436" text-anchor="end">last 30 days · faster laps with more commits · updated {today}</text></g></svg>""")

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
