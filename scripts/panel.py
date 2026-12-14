"""Generuje jeden panel-terminal (SVG) z calym profilem.

Uzycie (w GitHub Actions):
  python scripts/panel.py --user kovalczyq --theme dark \
      --header art/header-dark.svg --snake dist/github-snake-dark.svg \
      --out dist/panel-dark.svg
Karty statystyk, plakietki i font sa pobierane z internetu podczas budowania
i wklejane do srodka panelu.
"""
import argparse, base64, html, os, re, urllib.parse, urllib.request

# ---------- TU ZMIENIASZ TEKSTY ----------
TOP_CMD = "o mnie"
NAME = "Kacper K"          # font nazwy ma tylko te litery: po zmianie nazwy moze wygladac inaczej
TAGLINE = "# Hobby dev"
ABOUT = [
    "→ Głównie C++, aplikacje i cheaty",
    "→ Aktualnie: uczę się czegoś nowego każdego dnia",
]
# (nazwa na plakietce, ikona z simpleicons.org)
STACK = [
    ("C++", "cplusplus"),
    ("Visual Studio", "visualstudio"),
    ("VS Code", "visualstudiocode"),
    ("Git", "git"),
    ("Windows", "windows"),
]
# -----------------------------------------

THEMES = {
    "dark": dict(bg="#010409", bar="#161b22", border="#30363d", fg="#f0f6fc",
                 dim="#9198a1", prompt="#ffffff", badge="161B22", badge_logo="F0F6FC",
                 card=dict(bg="010409", border="30363D", title="F0F6FC", text="9198A1",
                           icon="F0F6FC", ring="F0F6FC")),
    "light": dict(bg="#f6f8fa", bar="#eaeef2", border="#d1d9e0", fg="#1f2328",
                  dim="#59636e", prompt="#1f2328", badge="1F2328", badge_logo="FFFFFF",
                  card=dict(bg="FFFFFF", border="D1D9E0", title="1F2328", text="59636E",
                            icon="1F2328", ring="1F2328")),
}
MONO = "'PanelMono', ui-monospace, Consolas, monospace"
SANS = "'Saira', system-ui, sans-serif"
W = 1660
X0 = 72
FONT_URL = "https://cdn.jsdelivr.net/npm/@fontsource/fira-code@5/files/fira-code-{sub}-{w}-normal.woff2"
RANGES = {
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,"
             "U+0329,U+2000-206F,U+20AC,U+2122,U+2190-2199,U+2212,U+2215,U+FEFF,U+FFFD",
    "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,"
                 "U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,"
                 "U+2113,U+2C60-2C7F,U+A720-A7FF",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-panel"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def try_get(url):
    try:
        return get(url)
    except Exception as e:  # panel ma sie zbudowac nawet gdy jakis serwis nie odpowiada
        print("UWAGA: nie udalo sie pobrac", url, "-", e)
        return None


def data_uri(raw, mime):
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


def svg_size(raw):
    tag = re.search(r"<svg[^>]*>", raw.decode("utf-8", "replace")).group(0)
    w = re.search(r"""\swidth=["']([\d.]+)""", tag)
    h = re.search(r"""\sheight=["']([\d.]+)""", tag)
    if w and h:
        return float(w.group(1)), float(h.group(1))
    vb = re.search(r"""viewBox=["']([^"']+)""", tag).group(1).replace(",", " ").split()
    return float(vb[2]), float(vb[3])


def mono_fonts():
    css = ""
    for w in (400, 500):
        for sub, rng in RANGES.items():
            raw = try_get(FONT_URL.format(sub=sub, w=w))
            if raw:
                css += (f"@font-face{{font-family:'PanelMono';font-weight:{w};unicode-range:{rng};"
                        f"src:url({data_uri(raw, 'font/woff2')}) format('woff2');}}")
    return css


def header_assets(path):
    """Bierze font nazwy (Saira) i zdjecie z istniejacego banera (art/header-*.svg)."""
    s = open(path, encoding="utf-8").read()
    fonts = "".join(f for f in re.findall(r"@font-face\{[^}]*\}", s) if "Saira" in f)
    img = re.search(r'<image href="(data:image/[^"]+)"', s)
    return fonts, (img.group(1) if img else None)


def snake_block(path, x, y, width):
    """Wkleja weza do panelu i ucina pasek postepu pod siatka."""
    s = open(path, encoding="utf-8").read()
    m = re.search(r"<svg([^>]*)>(.*)</svg>", s, re.S)
    attrs, inner = m.group(1), m.group(2)
    vx, vy, vw, vh = map(float, re.search(r'viewBox="([^"]+)"', attrs).group(1).split())
    grid_bottom = 7 * 16 + 4
    vh = min(vh, grid_bottom - vy)
    height = width * vh / vw
    out = (f'<svg x="{x}" y="{y}" width="{width}" height="{height:.1f}" '
           f'viewBox="{vx} {vy} {vw} {vh}" overflow="hidden">{inner}</svg>')
    return out, height


def t(x, y, text, size, fill, font=MONO, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{html.escape(font)}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{html.escape(text)}</text>')


def prompt(y, cmd, c):
    return (f'<text x="{X0}" y="{y}" font-family="{html.escape(MONO)}" font-size="30" font-weight="500" '
            f'fill="{c["prompt"]}">$ <tspan fill="{c["fg"]}">{html.escape(cmd)}</tspan></text>')


def badges(c):
    out = []
    for label, logo in STACK:
        url = ("https://img.shields.io/badge/" + urllib.parse.quote(label.replace("-", "--")) +
               f"-{c['badge']}?style=flat-square&logo={logo}&logoColor={c['badge_logo']}")
        raw = try_get(url)
        if raw:
            out.append(raw)
    return out


def cards(user, c):
    k = c["card"]
    stats = ("https://github-readme-stats.vercel.app/api?username=" + user +
             f"&show_icons=true&hide_rank=true&border_radius=12&custom_title=Stats&disable_animations=true"
             f"&bg_color={k['bg']}&border_color={k['border']}&title_color={k['title']}"
             f"&text_color={k['text']}&icon_color={k['icon']}")
    streak = ("https://streak-stats.demolab.com/?user=" + user +
              f"&background={k['bg']}&border={k['border']}&stroke={k['border']}&ring={k['ring']}"
              f"&fire={k['ring']}&currStreakNum={k['title']}&sideNums={k['title']}"
              f"&currStreakLabel={k['title']}&sideLabels={k['text']}&dates={k['text']}&border_radius=12&disable_animations=true")
    return [r for r in (try_get(stats), try_get(streak)) if r]


def build(theme, header, snake, user):
    c = THEMES[theme]
    saira, avatar = header_assets(header)
    parts = []

    # --- o mnie ---
    parts.append(prompt(141, TOP_CMD, c))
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

    # --- stack (plakietki) ---
    y += 80
    parts.append(prompt(y, "stack", c))
    y += 25
    bh, gap, x = 52, 14, X0
    for raw in badges(c):
        w, h = svg_size(raw)
        bw = w * bh / h
        if x + bw > W - X0:
            x, y = X0, y + bh + gap
        parts.append(f'<image href="{data_uri(raw, "image/svg+xml")}" x="{x:.1f}" y="{y}" '
                     f'width="{bw:.1f}" height="{bh}"/>')
        x += bw + gap
    y += bh

    # --- statystyki (karty) ---
    got = cards(user, c)
    if got:
        y += 80
        parts.append(prompt(y, "gh stats", c))
        y += 25
        sizes = [svg_size(r) for r in got]
        g = 24
        # obie karty na te sama wysokosc i cala szerokosc panelu
        ch = (W - 2 * X0 - g * (len(got) - 1)) / sum(w / h for w, h in sizes)
        x = X0
        for raw, (w, h) in zip(got, sizes):
            cw = w * ch / h
            parts.append(f'<image href="{data_uri(raw, "image/svg+xml")}" x="{x:.1f}" y="{y}" '
                         f'width="{cw:.1f}" height="{ch:.1f}"/>')
            x += cw + g
        y += ch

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

    style = (saira + mono_fonts() +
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
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "w", encoding="utf-8").write(build(a.theme, a.header, a.snake, a.user))
    print("ok", a.out)
