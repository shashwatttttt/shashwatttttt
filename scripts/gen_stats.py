"""Generates assets/stats.svg and assets/languages.svg from the GitHub API.
No third-party services: runs inside your own repo via GitHub Actions."""
import json, os, sys, urllib.request, html

USER = os.environ.get("GH_USER", "shashwatttttt")
TOKEN = os.environ.get("GITHUB_TOKEN")
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
SANS = "'Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")

import time, urllib.error

def api(path, tries=6):
    for n in range(tries):
        req = urllib.request.Request("https://api.github.com" + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"})
        if TOKEN: req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 502, 503) and n < tries - 1:
                time.sleep(2 + n * 2); continue
            raise

user = api(f"/users/{USER}")
repos, page = [], 1
while True:
    chunk = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
    repos += chunk
    if len(chunk) < 100: break
    page += 1
own = [r for r in repos if not r["fork"]]
stars = sum(r["stargazers_count"] for r in own)
forks = sum(r["forks_count"] for r in own)
langs = {}
for r in own[:80]:
    try:
        for k, v in api(f"/repos/{USER}/{r['name']}/languages").items(): langs[k] = langs.get(k, 0) + v
    except Exception as e:
        print("skip", r["name"], e, file=sys.stderr)

# ---------- stats.svg ----------
tiles = [("REPOSITORIES", user["public_repos"], "#58a6ff"), ("STARS EARNED", stars, "#d29922"),
         ("FOLLOWERS", user["followers"], "#a371f7"), ("FORKS", forks, "#3fb950")]
cw, gap, H = 180, 20, 120
W = len(tiles) * cw + (len(tiles) - 1) * gap
g = ""
for i, (lab, val, c) in enumerate(tiles):
    x, b = i * (cw + gap), i * 0.25
    g += f'''<g opacity="0"><animate attributeName="opacity" values="0;1" dur=".6s" begin="{b}s" fill="freeze"/><animateTransform attributeName="transform" type="translate" values="0 14;0 0" dur=".6s" begin="{b}s" fill="freeze"/>
<rect x="{x}" y="0" width="{cw}" height="{H}" rx="12" fill="#0d1117" stroke="{c}" stroke-opacity=".6" stroke-width="1.5"/>
<text x="{x+cw/2}" y="64" text-anchor="middle" font-family="{SANS}" font-size="40" font-weight="800" fill="{c}">{val}</text>
<text x="{x+cw/2}" y="94" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" fill="#8b949e" letter-spacing="1.5">{lab}</text></g>'''
open(os.path.join(OUT, "stats.svg"), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H+16}" viewBox="0 -4 {W} {H+16}">{g}</svg>')

# ---------- languages.svg ----------
COL = {"Python":"#3572A5","JavaScript":"#f1e05a","TypeScript":"#3178c6","HTML":"#e34c26","CSS":"#a371f7","Rust":"#dea584","C":"#8b949e","C++":"#f34b7d","Shell":"#89e051","Java":"#b07219","Kotlin":"#A97BFF","Go":"#00ADD8","Dockerfile":"#384d54","PowerShell":"#5391fe","Jupyter Notebook":"#DA5B0B"}
total = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
rows = ""
for i, (name, v) in enumerate(top):
    pct = v / total * 100
    y = 62 + i * 34
    c = COL.get(name, "#58a6ff")
    bw = max(4, 440 * pct / 100 / (top[0][1] / total))  # scale so the top language fills the bar
    b = 0.2 + i * 0.15
    rows += f'''<text x="28" y="{y+4}" font-family="{MONO}" font-size="13" fill="#e6edf3">{html.escape(name)}</text>
<rect x="190" y="{y-8}" width="440" height="14" rx="7" fill="#161b22"/>
<rect x="190" y="{y-8}" width="0" height="14" rx="7" fill="{c}"><animate attributeName="width" from="0" to="{bw:.0f}" dur="1s" begin="{b}s" fill="freeze"/></rect>
<text x="{652}" y="{y+4}" font-family="{MONO}" font-size="12" fill="#8b949e">{pct:.1f}%</text>'''
LH = 62 + len(top) * 34 + 6
open(os.path.join(OUT, "languages.svg"), "w").write(f'''<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{LH}" viewBox="0 0 780 {LH}">
<rect x="1" y="1" width="778" height="{LH-2}" rx="12" fill="#0d1117" stroke="#30363d" stroke-width="2"/>
<text x="28" y="34" font-family="{MONO}" font-size="13" font-weight="700" fill="#e6edf3" letter-spacing="3">TOP LANGUAGES</text>
{rows}</svg>''')
print("done", USER, "repos", user["public_repos"], "stars", stars, "followers", user["followers"], "langs", [(k, round(v/total*100,1)) for k, v in top])
