"""Karty statystyk liczone z prawdziwego kalendarza GitHuba (dist/data.json).

  python scripts/cards.py --data dist/data.json --theme dark --out dist
  -> dist/stats-dark.svg, dist/streak-dark.svg
"""
import argparse, datetime as dt, json, os

THEMES = {
    "dark": dict(bg="#010409", border="#30363d", fg="#f0f6fc", dim="#9198a1"),
    "light": dict(bg="#ffffff", border="#d1d9e0", fg="#1f2328", dim="#59636e"),
}
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Sans-Serif"
MONTHS = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"]
W, H = 495, 195

ICONS = {  # proste ikony 16x16
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97"
            ".719 4.192a.75.75 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194"
            "L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z",
    "cal": "M4.75 0a.75.75 0 0 1 .75.75V2h5V.75a.75.75 0 0 1 1.5 0V2h1.25c.966 0 1.75.784 1.75 1.75"
           "v10.5A1.75 1.75 0 0 1 13.25 16H2.75A1.75 1.75 0 0 1 1 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75"
           "A.75.75 0 0 1 4.75 0ZM2.5 7.5v6.75c0 .138.112.25.25.25h10.5a.25.25 0 0 0 .25-.25V7.5Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5"
            "h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1"
            "v6.708A2.486 2.486 0 0 1 4.5 9h8Z",
    "people": "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0"
              ".75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM5.5 3.5a2 2 0 1 0 0 4"
              " 2 2 0 0 0 0-4Z",
    "flame": "M7.998 14.5c2.832 0 5-1.98 5-4.5 0-1.463-.68-2.19-1.879-3.383l-.036-.037c-1.013-1.008-2.3-2.29-2.834-4.434"
             "-.322.256-.63.579-.864.953-.432.696-.621 1.58-.046 2.73.473.947.67 2.284-.278 3.232-.61.61-1.545.84"
             "-2.403.633a2.79 2.79 0 0 1-1.436-.874A3.198 3.198 0 0 0 3 10c0 2.53 2.164 4.5 4.998 4.5Z",
}


def fmt(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def rng(a, b):
    return fmt(a) if a == b else f"{fmt(a)} – {fmt(b)}"


def plural(n, one, few, many):
    if n == 1:
        return one
    return few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many


def analyze(days):
    items = sorted((dt.date.fromisoformat(k), v) for k, v in days.items())
    total = sum(v for _, v in items)
    # najdluzszy streak (pierwszy z najdluzszych, jak na GitHubie)
    best, best_rng, run_start, run = 0, None, None, 0
    for d, v in items:
        if v:
            run_start = d if run == 0 else run_start
            run += 1
            if run > best:
                best, best_rng = run, (run_start, d)
        else:
            run = 0
    # aktualny streak (dzisiaj bez commita go nie przerywa)
    seq = items[:-1] if items and items[-1][1] == 0 else items
    cur, cur_end, cur_start = 0, None, None
    for d, v in reversed(seq):
        if not v:
            break
        cur += 1
        cur_end = cur_end or d
        cur_start = d
    first = next((d for d, v in items if v), items[0][0])
    last_year = dt.date.today() - dt.timedelta(days=365)
    year_total = sum(v for d, v in items if d > last_year)
    top = max(items, key=lambda x: x[1])
    return dict(total=total, first=first, best=best, best_rng=best_rng,
                cur=cur, cur_rng=(cur_start, cur_end) if cur else None,
                year_total=year_total, top=top)


def frame(c, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{c["bg"]}" stroke="{c["border"]}"/>'
            f'{body}</svg>')


def text(x, y, s, size, fill, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{s}</text>')


def stats_card(c, data, a):
    rows = [
        ("star", "Zdobyte gwiazdki", data["stats"]["stars"]),
        ("cal", "Kontrybucje (ostatni rok)", a["year_total"]),
        ("repo", "Publiczne repozytoria", data["stats"]["repos"]),
        ("people", "Followersi", data["followers"]),
        ("flame", "Rekord dnia", f'{a["top"][1]} · {fmt(a["top"][0])}'),
    ]
    out = [text(25, 38, "Statystyki", 18, c["fg"], 600)]
    for i, (icon, label, val) in enumerate(rows):
        y = 70 + i * 26
        if icon == "people":
            out.append(f'<g transform="translate(25 {y - 12})" fill="{c["fg"]}"><circle cx="8" cy="4.5" r="3.5"/>'
                       f'<path d="M1.5 15.5c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6Z"/></g>')
        else:
            out.append(f'<path transform="translate(25 {y - 12})" d="{ICONS[icon]}" fill="{c["fg"]}"/>')
        out.append(text(50, y, label + ":", 14, c["dim"], 600))
        out.append(text(W - 25, y, val, 14, c["fg"], 600, "end"))
    return frame(c, "".join(out))


def streak_card(c, a):
    col = W / 3
    out = []
    # lewa: wszystkie kontrybucje
    out.append(text(col / 2, 96, a["total"], 28, c["fg"], 700, "middle"))
    out.append(text(col / 2, 126, "Wszystkie kontrybucje", 13, c["dim"], 400, "middle"))
    out.append(text(col / 2, 150, f'{fmt(a["first"])} – dziś', 11, c["dim"], 400, "middle"))
    # srodek: aktualny streak w kolku z plomykiem
    cx = W / 2
    out.append(f'<circle cx="{cx}" cy="80" r="40" fill="none" stroke="{c["fg"]}" stroke-width="5"/>')
    out.append(f'<rect x="{cx - 13}" y="28" width="26" height="22" fill="{c["bg"]}"/>')
    out.append(f'<path transform="translate({cx - 9} 26) scale(1.15)" d="{ICONS["flame"]}" fill="{c["fg"]}"/>')
    out.append(text(cx, 92, a["cur"], 28, c["fg"], 700, "middle"))
    out.append(text(cx, 146, "Aktualny streak", 14, c["fg"], 700, "middle"))
    cur = rng(*a["cur_rng"]) if a["cur_rng"] else "—"
    out.append(text(cx, 168, cur, 11, c["dim"], 400, "middle"))
    # prawa: najdluzszy streak
    rx = W - col / 2
    out.append(text(rx, 96, a["best"], 28, c["fg"], 700, "middle"))
    out.append(text(rx, 126, "Najdłuższy streak", 13, c["dim"], 400, "middle"))
    out.append(text(rx, 150, rng(*a["best_rng"]) if a["best_rng"] else "—", 11, c["dim"], 400, "middle"))
    for x in (col, 2 * col):
        out.append(f'<line x1="{x}" y1="28" x2="{x}" y2="170" stroke="{c["border"]}"/>')
    return frame(c, "".join(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--theme", choices=THEMES, default="dark")
    ap.add_argument("--out", required=True)
    o = ap.parse_args()
    data = json.load(open(o.data, encoding="utf-8"))
    a = analyze(data["days"])
    c = THEMES[o.theme]
    os.makedirs(o.out, exist_ok=True)
    open(os.path.join(o.out, f"stats-{o.theme}.svg"), "w", encoding="utf-8").write(stats_card(c, data, a))
    open(os.path.join(o.out, f"streak-{o.theme}.svg"), "w", encoding="utf-8").write(streak_card(c, a))
    print("ok", {k: v for k, v in a.items() if k != "top"}, a["top"])


if __name__ == "__main__":
    main()
