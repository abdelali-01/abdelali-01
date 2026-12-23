"""Draws my contribution graph rearranging itself to spell ABDELALI.

Reads the public contribution calendar and writes assets/graph-{dark,light}.svg.
Standard library only. Run: python scripts/graph.py
"""
import re
import sys
import urllib.request
from pathlib import Path

USER = "abdelali-01"
OUT = Path(__file__).resolve().parent.parent / "assets"
COLS, PITCH, CELL = 53, 28.6, 23
THEMES = {
    "dark": dict(main="#6D66F5", cell="#1B1F2B", levels=["", "#3B3790", "#5A52E0", "#8B84FF", "#FBBF24"]),
    "light": dict(main="#4F46E5", cell="#ECEBFA", levels=["", "#C7C9FB", "#8F8DF3", "#4F46E5", "#F59E0B"]),
}
LETTERS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "I": ["111", "010", "010", "010", "010", "010", "111"],
}


def fetch():
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "profile-graph"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf8")


def parse(html):
    """Active days as (column, row, level), keeping the latest 53 weeks."""
    days = []
    for td in re.findall(r"<td[^>]*data-date[^>]*>", html):
        row = re.search(r"contribution-day-component-(\d+)-(\d+)", td)
        level = re.search(r'data-level="([0-4])"', td)
        if row and level:
            days.append((int(row[2]), int(row[1]), int(level[1])))
    if len(days) < 350 or not any(d[2] for d in days):
        sys.exit(f"Unexpected calendar ({len(days)} days found), keeping the current graph.")
    shift = max(0, max(d[0] for d in days) - COLS + 1)
    return sorted((x - shift, r, l) for x, r, l in days if l and x >= shift)


def targets():
    out, col = [], 4
    for ch in "ABDELALI":
        for r, row in enumerate(LETTERS[ch]):
            out += [(col + k, r) for k, bit in enumerate(row) if bit == "1"]
        col += len(LETTERS[ch][0]) + 1
    return sorted(out)


def draw(active, theme):
    c, goal = THEMES[theme], targets()
    # Spread the letters' cells evenly over the active days, left to right.
    # With too few active days, the remaining letter cells simply fade in.
    n = min(len(goal), len(active))
    pick = lambda size, i: round(i * (size - 1) / max(1, n - 1))
    pairs = {pick(len(active), i): pick(len(goal), i) for i in range(n)}
    X, Y = (lambda x: 2 + x * PITCH), (lambda r: 6 + r * PITCH)
    rect = lambda x, r, fill, extra="": (
        f'<rect {extra}x="{X(x):.1f}" y="{Y(r):.1f}" width="{CELL}" height="{CELL}" rx="5" fill="{fill}"/>'
    )
    s = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1520 212" role="img" aria-label="Abdelali, written with my contribution graph">',
        "<style>.m{animation:m 13s cubic-bezier(.65,0,.2,1) infinite both}"
        "@keyframes m{0%,14%{transform:translate(var(--x),var(--y));fill:var(--c)}"
        f"26%,88%{{transform:none;fill:{c['main']}}}"
        "98%,100%{transform:translate(var(--x),var(--y));fill:var(--c)}}"
        ".f{opacity:0;animation:f 13s ease-in-out infinite both}"
        "@keyframes f{0%,14%{opacity:1}20%,92%{opacity:0}99%,100%{opacity:1}}"
        ".n{animation:n 13s ease-in-out infinite both}"
        "@keyframes n{0%,16%{opacity:0}26%,88%{opacity:1}96%,100%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>",
    ]
    s += [rect(x, r, c["cell"]) for x in range(COLS) for r in range(7)]
    for i, (x, r, level) in enumerate(active):
        delay = f"animation-delay:{x * .018:.2f}s"
        if i in pairs:
            tx, tr = goal[pairs[i]]
            move = f"--x:{(x - tx) * PITCH:.1f}px;--y:{(r - tr) * PITCH:.1f}px;--c:{c['levels'][level]}"
            s.append(rect(tx, tr, c["main"], f'class="m" style="{move};{delay}" '))
        else:
            s.append(rect(x, r, c["levels"][level], f'class="f" style="{delay}" '))
    s += [rect(*goal[j], c["main"], 'class="n" ') for j in range(len(goal)) if j not in pairs.values()]
    return "".join(s) + "</svg>\n"


if __name__ == "__main__":
    active = parse(fetch())
    for theme in THEMES:
        (OUT / f"graph-{theme}.svg").write_text(draw(active, theme), encoding="utf8", newline="\n")
    print(f"Drew {len(active)} active days.")
