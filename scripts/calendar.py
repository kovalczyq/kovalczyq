"""Rysuje kalendarz kontrybucji rok po roku (SVG) z dist/data.json.

  python scripts/calendar.py --data dist/data.json --theme dark --out dist/calendar-dark.svg
"""
import argparse, datetime as dt, json

THEMES = {
    "dark": dict(bg="#010409", border="#30363d", fg="#f0f6fc", dim="#9198a1",
                 lv=["#2a2f37", "#555c66", "#878e98", "#c2c8cf", "#ffffff"]),
    "light": dict(bg="#f6f8fa", border="#d1d9e0", fg="#1f2328", dim="#59636e",
                  lv=["#e6e9ed", "#c2c8cf", "#878e98", "#555c66", "#1f2328"]),
}
MONTHS = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"]
FONT = "ui-monospace, 'Cascadia Mono', Consolas, monospace"
CELL, GAP = 14, 3
STEP = CELL + GAP
LEFT, TOP = 150, 24


def plural(n):
    if n == 1:
        return "kontrybucja"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "kontrybucje"
    return "kontrybucji"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--theme", choices=THEMES, default="dark")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    c = THEMES[a.theme]
    days = json.load(open(a.data, encoding="utf-8"))["days"]
    years = sorted({int(d[:4]) for d in days}, reverse=True)

    W = LEFT + 54 * STEP + 30
    block = 22 + 7 * STEP + 34
    H = TOP + block * len(years) + 10
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="Kontrybucje rok po roku">',
           f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{c["bg"]}" stroke="{c["border"]}"/>']

    for i, y in enumerate(years):
        y0 = TOP + i * block
        vals = {d: n for d, n in days.items() if d.startswith(str(y))}
        total = sum(vals.values())
        mx = max([1] + list(vals.values()))
        out.append(f'<text x="30" y="{y0 + 22 + 3 * STEP}" font-family="{FONT}" font-size="22" '
                   f'font-weight="700" fill="{c["fg"]}">{y}</text>')
        out.append(f'<text x="30" y="{y0 + 22 + 3 * STEP + 26}" font-family="{FONT}" font-size="13" '
                   f'fill="{c["dim"]}">{total} {plural(total)}</text>')
        start = dt.date(y, 1, 1)
        offset = (start.weekday() + 1) % 7          # niedziela na gorze, jak na GitHubie
        d, last_m = start, -1
        while d.year == y:
            idx = (d - start).days + offset
            col, row = idx // 7, idx % 7
            x = LEFT + col * STEP
            if d.month - 1 != last_m:
                last_m = d.month - 1
                lx = x if row == 0 else x + STEP
                out.append(f'<text x="{lx}" y="{y0 + 12}" font-family="{FONT}" font-size="11" '
                           f'fill="{c["dim"]}">{MONTHS[last_m]}</text>')
            n = vals.get(d.isoformat())
            if n is not None:
                r = n / mx
                lvl = 0 if not n else 4 if r > .75 else 3 if r > .5 else 2 if r > .25 else 1
                out.append(f'<rect x="{x}" y="{y0 + 22 + row * STEP}" width="{CELL}" height="{CELL}" '
                           f'rx="3" fill="{c["lv"][lvl]}"/>')
            d += dt.timedelta(days=1)

    out.append("</svg>")
    open(a.out, "w", encoding="utf-8").write("\n".join(out))
    print("ok", a.out, years)


if __name__ == "__main__":
    main()
