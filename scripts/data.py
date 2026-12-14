"""Zbiera dane do interaktywnej strony: kontrybucje z kazdego roku, streaki i repozytoria.

  python scripts/data.py --user kovalczyq --header art/header-dark.svg --out dist/data.json
"""
import argparse, datetime as dt, html, json, os, re, urllib.request


def get(url, api=False):
    headers = {"User-Agent": "profile-panel"}
    tok = os.environ.get("GITHUB_TOKEN")
    if api and tok:
        headers["Authorization"] = f"Bearer {tok}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def year_days(user, year):
    page = get(f"https://github.com/users/{user}/contributions?from={year}-01-01&to={year}-12-31")
    ids = dict(re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)"', page))
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)', page))
    days = {}
    for date, cid in ids.items():
        tip = html.unescape(tips.get(cid, ""))
        m = re.match(r"\s*([\d,]+) contribution", tip)
        days[date] = int(m.group(1).replace(",", "")) if m else 0
    return days


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--header")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    profile = json.loads(get(f"https://api.github.com/users/{a.user}", api=True))
    first = int(profile["created_at"][:4])
    today = dt.date.today()
    days = {}
    for y in range(first, today.year + 1):
        days.update({d: c for d, c in year_days(a.user, y).items() if d <= today.isoformat()})

    ordered = sorted(days.items())
    longest = run = 0
    for _, c in ordered:
        run = run + 1 if c else 0
        longest = max(longest, run)
    seq = [c for _, c in ordered]
    if seq and seq[-1] == 0:          # dzis jeszcze bez commita = streak trwa
        seq = seq[:-1]
    current = 0
    for c in reversed(seq):
        if not c:
            break
        current += 1

    repos = json.loads(get(f"https://api.github.com/users/{a.user}/repos?per_page=100&sort=updated", api=True))
    repos = [dict(name=r["name"], url=r["html_url"], desc=r["description"] or "",
                  lang=r["language"] or "", stars=r["stargazers_count"], updated=r["pushed_at"])
             for r in repos if not r["fork"] and r["name"] != a.user]

    avatar = profile["avatar_url"]
    if a.header and os.path.exists(a.header):
        m = re.search(r'<image href="(data:image/[^"]+)"', open(a.header, encoding="utf-8").read())
        if m:
            avatar = m.group(1)

    data = dict(
        user=a.user, generated=dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        avatar=avatar, followers=profile["followers"],
        stats=dict(total=sum(c for _, c in ordered), current=current, longest=longest,
                   stars=sum(r["stars"] for r in repos), repos=len(repos)),
        days=dict(ordered), repos=repos,
    )
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(data, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
    print("ok", a.out, data["stats"])


if __name__ == "__main__":
    main()
