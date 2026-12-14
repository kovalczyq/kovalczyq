"""Generuje jeden panel-terminal (SVG) z calym profilem.

Uzycie (w GitHub Actions):
  python scripts/panel.py --user kovalczyq --theme dark \
      --header art/header-dark.svg --snake dist/github-snake-dark.svg \
      --out dist/panel-dark.svg
Statystyki sa pobierane z GitHub GraphQL (zmienna GITHUB_TOKEN).
Do testow mozna podac --mock '{"total":114,...}'.
"""
import argparse, datetime as dt, html, json, os, re, urllib.request

# ---------- TU ZMIENIASZ TEKSTY ----------
NAME = "Kacper K"
TAGLINE = "# Hobby dev"
ABOUT = [
    "→ Głównie C++, aplikacje i cheaty",
    "→ Aktualnie: uczę się czegoś nowego każdego dnia",
]
STACK = "C++ · Visual Studio · VS Code · Git · Windows"
# -----------------------------------------

THEMES = {
    "dark": dict(bg="#010409", bar="#161b22", border="#30363d", fg="#f0f6fc",
                 dim="#9198a1", prompt="#ffffff", box="#0d1117"),
    "light": dict(bg="#f6f8fa", bar="#eaeef2", border="#d1d9e0", fg="#1f2328",
                  dim="#59636e", prompt="#1f2328", box="#ffffff"),
}
MONO = "'Fira Code', ui-monospace, Consolas, monospace"
SANS = "'Saira', system-ui, sans-serif"
W = 1660
X0 = 72


def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-panel"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]


def fetch_stats(user, token):
    base = gql(
        """query($u:String!){user(login:$u){createdAt
        repositories(ownerAffiliations:OWNER,isFork:false,first:100){nodes{stargazerCount}}
        contributionsCollection{totalCommitContributions}}}""",
        {"u": user}, token)["user"]
    stars = sum(n["stargazerCount"] for n in base["repositories"]["nodes"])
    commits = base["contributionsCollection"]["totalCommitContributions"]

    created = dt.datetime.fromisoformat(base["createdAt"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    days = {}
    start = created
    while start < now:
        end = min(start + dt.timedelta(days=365), now)
        cal = gql(
            """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
            contributionsCollection(from:$f,to:$t){contributionCalendar{
            weeks{contributionDays{date contributionCount}}}}}}""",
            {"u": user, "f": start.isoformat(), "t": end.isoformat()}, token)
        for w in cal["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
        start = end

    ordered = sorted(days.items())
    total = sum(c for _, c in ordered)
    longest = run = 0
    for _, c in ordered:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    # aktualny streak: dzisiaj bez commita jeszcze go nie przerywa
    current = 0
    seq = [c for _, c in ordered]
    if seq and seq[-1] == 0:
        seq = seq[:-1]
    for c in reversed(seq):
        if c == 0:
            break
        current += 1
    return dict(total=total, current=current, longest=longest,
                commits=commits, stars=stars)


def header_assets(path):
    """Bierze fonty i zdjecie z istniejacego banera (art/header-*.svg)."""
    s = open(path, encoding="utf-8").read()
    fonts = "".join(re.findall(r"@font-face\{[^}]*\}", s))
    img = re.search(r'<image href="(data:image/[^"]+)"', s)
    return fonts, (img.group(1) if img else None)


def snake_block(path, x, y, width):
    """Wkleja weza do panelu i ucina pasek postepu pod siatka."""
    s = open(path, encoding="utf-8").read()
    m = re.search(r"<svg([^>]*)>(.*)</svg>", s, re.S)
    attrs, inner = m.group(1), m.group(2)
    vx, vy, vw, vh = map(float, re.search(r'viewBox="([^"]+)"', attrs).group(1).split())
    grid_bottom = 7 * 16 + 4          # 7 rzedow po 16px + maly margines
    vh = min(vh, grid_bottom - vy)    # wszystko nizej (pasek) jest ucinane
    height = width * vh / vw
    out = (f'<svg x="{x}" y="{y}" width="{width}" height="{height:.1f}" '
           f'viewBox="{vx} {vy} {vw} {vh}" overflow="hidden">{inner}</svg>')
    return out, height


def t(x, y, text, size, fill, font=MONO, weight=400, anchor="start", cls=""):
    c = f' class="{cls}"' if cls else ""
    return (f'<text{c} x="{x}" y="{y}" font-family="{html.escape(font)}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{html.escape(text)}</text>')


def prompt(y, cmd, c):
    return (f'<text x="{X0}" y="{y}" font-family="{html.escape(MONO)}" font-size="30" font-weight="500" '
            f'fill="{c["prompt"]}">$ <tspan fill="{c["fg"]}">{html.escape(cmd)}</tspan></text>')


def build(stats, theme, header, snake, user):
    c = THEMES[theme]
    fonts, avatar = header_assets(header)
    parts = []
    y = 60

    # --- whoami ---
    parts.append(prompt(141, "whoami", c))
    parts.append(t(X0, 250, NAME, 92, c["fg"], SANS, 700))
    parts.append(t(X0, 313, TAGLINE, 28, c["dim"], weight=500))
    if avatar:
        parts.append(f'<image href="{avatar}" x="1412" y="132" width="176" height="176" '
                     f'preserveAspectRatio="xMidYMid slice" clip-path="url(#p-icon)"/>')
        parts.append(f'<rect x="1412" y="132" width="176" height="176" rx="20" fill="none" '
                     f'stroke="{c["border"]}" stroke-width="2"/>')
    y = 380
    parts.append(f'<rect x="{X0}" y="{y}" width="{W - 2 * X0}" height="2" fill="{c["border"]}"/>')

    # --- about ---
    y += 70
    parts.append(prompt(y, "cat about.txt", c))
    for line in ABOUT:
        y += 45
        parts.append(t(X0, y, line, 28, c["dim"]))
    y += 45
    parts.append(t(X0, y, f"→ Stack: {STACK}", 28, c["dim"]))

    # --- stats ---
    y += 80
    parts.append(prompt(y, "gh stats", c))
    y += 30
    boxes = [
        (stats["total"], "contributions"),
        (stats["current"], "current streak"),
        (stats["longest"], "longest streak"),
        (stats["commits"], "commits / rok"),
        (stats["stars"], "stars"),
    ]
    gap = 24
    bw = (W - 2 * X0 - gap * (len(boxes) - 1)) / len(boxes)
    bh = 150
    for i, (num, label) in enumerate(boxes):
        bx = X0 + i * (bw + gap)
        parts.append(f'<rect x="{bx:.1f}" y="{y}" width="{bw:.1f}" height="{bh}" rx="14" '
                     f'fill="{c["box"]}" stroke="{c["border"]}" stroke-width="2"/>')
        cx = bx + bw / 2
        parts.append(t(f"{cx:.1f}", y + 82, str(num), 60, c["fg"], SANS, 700, "middle"))
        parts.append(t(f"{cx:.1f}", y + 122, label, 22, c["dim"], anchor="middle"))
    y += bh

    # --- snake ---
    y += 80
    parts.append(prompt(y, "snake --eat contributions", c))
    y += 20
    block, sh = snake_block(snake, X0, y, W - 2 * X0)
    parts.append(block)
    y += sh

    # --- projects ---
    y += 60
    parts.append(prompt(y, "ls ~/projects", c))
    y += 45
    parts.append(t(X0, y, "→ przypięte projekty znajdziesz poniżej", 28, c["dim"]))
    parts.append(f'<g class="p-arrow"><path d="M{W - 130} {y - 70} v62 m-24 -24 l24 24 l24 -24" '
                 f'fill="none" stroke="{c["fg"]}" stroke-width="6" stroke-linecap="round" '
                 f'stroke-linejoin="round"/></g>')
    y += 60
    parts.append(f'<text x="{X0}" y="{y}" font-family="{html.escape(MONO)}" font-size="30" '
                 f'font-weight="500" fill="{c["prompt"]}">$ </text>')
    parts.append(f'<rect class="p-blink" x="{X0 + 38}" y="{y - 26}" width="17" height="32" fill="{c["fg"]}"/>')
    y += 50
    H = int(y)

    style = (fonts +
             "text{white-space:pre}"
             ".p-blink{animation:p-blink 1.05s step-end infinite}@keyframes p-blink{50%{opacity:0}}"
             ".p-arrow{animation:p-arrow 1.4s ease-in-out infinite}"
             "@keyframes p-arrow{0%,100%{transform:translateY(0)}50%{transform:translateY(10px)}}"
             "@media (prefers-reduced-motion:reduce){.p-blink,.p-arrow{animation:none}}")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(NAME)}: {html.escape(TAGLINE)}">
<title>{html.escape(NAME)} — @{user}</title>
<style>{style}</style>
<defs><clipPath id="p-icon"><rect x="1412" y="132" width="176" height="176" rx="20"/></clipPath></defs>
<rect width="{W}" height="{H}" rx="20" fill="{c["bg"]}"/>
<path d="M0 20 a20 20 0 0 1 20 -20 h{W - 40} a20 20 0 0 1 20 20 v40 h-{W}z" fill="{c["bar"]}"/>
<rect y="58" width="{W}" height="2" fill="{c["border"]}"/>
<circle cx="36" cy="30" r="9" fill="#ff5f57"/><circle cx="66" cy="30" r="9" fill="#febc2e"/><circle cx="96" cy="30" r="9" fill="#28c840"/>
{t(W / 2, 38, f"@{user} — zsh", 24, c["dim"], anchor="middle")}
{chr(10).join(parts)}
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="19" fill="none" stroke="{c["border"]}" stroke-width="2"/>
</svg>
'''


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--theme", choices=THEMES, default="dark")
    ap.add_argument("--header", required=True)
    ap.add_argument("--snake", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mock")
    a = ap.parse_args()
    stats = json.loads(a.mock) if a.mock else fetch_stats(a.user, os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "w", encoding="utf-8").write(build(stats, a.theme, a.header, a.snake, a.user))
    print("ok", a.out, stats)
