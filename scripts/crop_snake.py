"""Ucina pasek postepu pod wezem: python scripts/crop_snake.py dist/github-snake.svg ..."""
import re, sys

for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)"', s)
    vx, vy, vw, vh = map(float, m.groups())
    nh = min(vh, 7 * 16 + 4 - vy)          # 7 rzedow po 16px + margines
    s = s.replace(m.group(0), f'viewBox="{vx:g} {vy:g} {vw:g} {nh:g}"', 1)
    s = re.sub(r'(<svg[^>]*?\sheight=")[\d.]+', lambda k: k.group(1) + f"{nh:g}", s, count=1)
    open(path, "w", encoding="utf-8").write(s)
    print("ok", path, vh, "->", nh)
