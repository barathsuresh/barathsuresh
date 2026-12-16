"""Writes your latest public commits and most used languages into assets/top.svg."""
import collections
import datetime
import json
import os
import random
import re
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path

USER = "barathsuresh"
COUNT, SECONDS = 5, 4
FILE = Path(__file__).resolve().parent.parent / "assets" / "top.svg"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


# notebooks and markup count bytes that are mostly output or layout, so they would skew the shares
SKIP = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "CMake", "Dockerfile", "Makefile"}
SHORT = {"JavaScript": "JS", "TypeScript": "TS"}


def api(url):
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "Accept": "application/vnd.github+json", "User-Agent": USER})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_languages():
    """Bytes of code per language over your own public repos (no forks)."""
    totals = collections.Counter()
    for page in range(1, 11):
        repos = api(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}")
        for repo in repos:
            if not repo["fork"] and not repo["private"]:
                totals.update(api(repo["languages_url"]))
        if len(repos) < 100:
            break
    return totals


def language_line(totals, count=6):
    kept = collections.Counter({k: v for k, v in totals.items() if k not in SKIP})
    whole = sum(kept.values())
    return " \u00b7 ".join(f"{SHORT.get(name, name)} {size / whole:.0%}"
                           for name, size in kept.most_common(count))


def counting(line, x, y, size):
    """The line with every digit counting up from zero, then holding, in a 14 second loop."""
    step, row = size * 0.602, 24
    still = [(i, c) for i, c in enumerate(line) if not c.isdigit() and c != " "]
    frames = "".join(
        f"@keyframes n{d}{{0%,22%{{transform:translateY({d * row}px);animation-timing-function:steps({d})}}"
        f"34%,100%{{transform:translateY(0)}}}}" for d in range(1, 10))
    out = (f"<style>@media (prefers-reduced-motion:no-preference){{{frames}}}</style>"
           f'<clipPath id="lc"><rect x="{x - 4}" y="{y - 15}" width="760" height="20"/></clipPath>'
           f'<g font-family="{MONO}" font-size="{size}" font-weight="700" fill="#161616">'
           f'<text x="{" ".join(f"{x + i * step:.1f}" for i, _ in still)}" y="{y}">'
           f'{escape("".join(c for _, c in still))}</text><g clip-path="url(#lc)">')
    for i, c in enumerate(line):
        if c.isdigit():
            d = int(c)
            move = f' style="animation:n{d} 14s linear infinite"' if d else ""
            out += (f"<g{move}>" + "".join(
                f'<text x="{x + i * step:.1f}" y="{y - (d - k) * row}">{k}</text>' for k in range(d + 1)) + "</g>")
    return out + "</g></g>"


def update_languages(svg, line):
    """Only the values sit between the markers, so effects added around the label and row survive."""
    block = "<!--langs-->" + counting(line, 200, 1290, 17) + "<!--/langs-->"
    if "<!--langs-->" in svg:
        return re.sub(r"<!--langs-->.*?<!--/langs-->", lambda _: block, svg, flags=re.S)
    # first run: move the divider and the two lines under it down to make room for the new row
    for old, new in (('M44 1293H956', 'M44 1305H956'), ('y="1325"', 'y="1333"'), ('y="1359"', 'y="1365"')):
        if old not in svg:
            raise SystemExit("skills layout not found in top.svg")
        svg = svg.replace(old, new)
    label = ('<text x="44" y="1290" font-family="Helvetica,Arial,sans-serif" font-size="12" font-weight="700" '
             'fill="#55534e" letter-spacing="2">MOST USED</text>')
    end = svg.index('<path d="M44 1305H956"')
    return svg[:end] + label + block + svg[end:]


def fetch():
    query = urllib.parse.urlencode(
        {"q": f"author:{USER}", "sort": "author-date", "order": "desc", "per_page": 30})
    request = urllib.request.Request(
        "https://api.github.com/search/commits?" + query,
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Accept": "application/vnd.github+json", "User-Agent": USER})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["items"]


def pick(items):
    commits = {}
    for item in items:
        if item["repository"].get("full_name", "").lower() == f"{USER}/{USER}":
            continue
        message = item["commit"]["message"].strip()
        if item["repository"]["private"] or not message or message.startswith("Merge "):
            continue
        # keep printable characters only, so the SVG stays valid
        title = "".join(c for c in message.splitlines()[0] if c.isprintable())
        if len(title) > 56:
            title = title[:53] + "..."
        date = datetime.date.fromisoformat(item["commit"]["author"]["date"][:10])
        commits.setdefault(item["sha"], (title, date.strftime("%d %b %Y").upper()))
    return list(commits.items())[:COUNT]


def text(x, y, value, size, color, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" '
            f'font-weight="700" fill="{color}" {extra}>{escape(value)}</text>')


ROW, FILL, ROLL = 40, 6, 0.7  # drum row height, random characters per roll, roll seconds
HEX = "0123456789abcdef"


def drums(values, xs, y, size, color, name, seed):
    """One rolling column per character, ending each roll on the next commit's character."""
    rng = random.Random(seed)  # same commits give the same file
    out = [f'<g font-family="{MONO}" font-size="{size}" font-weight="700" fill="{color}" '
           f'text-anchor="middle" clip-path="url(#{name})">']
    for i, x in enumerate(xs):
        real = [value[i] for value in values]
        strip = []
        for n, char in enumerate(real):
            following = real[(n + 1) % len(real)]
            if name == "dc" and following.isdigit():
                pool = "0123456789"
            else:
                pool = HEX if following in HEX else "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            strip.append(char)
            if len(real) > 1:
                strip += [" " if following == " " else rng.choice(pool) for _ in range(FILL)]
        strip.append(real[0])  # seamless loop
        out.append(f'<g class="dr" style="animation-delay:{i * 0.025:.3f}s">'
                   + "".join(f'<text x="{x:.1f}" y="{y + r * ROW}">{escape(c)}</text>'
                             for r, c in enumerate(strip) if c != " ")
                   + "</g>")
    return "".join(out) + "</g>"


def render(commits):
    count = len(commits)
    total = count * SECONDS
    shas = [sha for sha, _ in commits]
    dates = [date for _, (_, date) in commits]
    css = ""
    if count > 1:
        frames = "0%{transform:translateY(0)}"
        for n in range(count):
            here, there = n * (FILL + 1) * ROW, (n + 1) * (FILL + 1) * ROW
            frames += (f"{((n + 1) * SECONDS - ROLL) / total * 100:.3f}%"
                       f"{{transform:translateY(-{here}px);animation-timing-function:steps({FILL + 1})}}"
                       f"{(n + 1) / count * 100:.3f}%{{transform:translateY(-{there}px)}}")
        css = ("<style>@media (prefers-reduced-motion:no-preference){"
               f".rc{{animation:rc {total}s steps(1) infinite}}"
               f".dr{{animation:dr {total}s linear infinite}}"
               f".tw{{animation:tw {total}s infinite;transform-origin:44px 0}}}}"
               f"@keyframes rc{{0%{{opacity:1}}{100 / count:.3f}%{{opacity:0}}}}"
               f"@keyframes dr{{{frames}}}"
               f"@keyframes tw{{0%{{transform:scaleX(0)}}{35 / count:.3f}%,100%{{transform:scaleX(1)}}}}</style>")
    out = [css, text(44, 573, "commit", 22, "#55534e"),
           '<clipPath id="hc"><rect x="136" y="549" width="660" height="32"/></clipPath>',
           '<clipPath id="dc"><rect x="840" y="558" width="120" height="22"/></clipPath>',
           drums(shas, [154 + i * 16 for i in range(40)], 573, 22, "#161616", "hc", "".join(shas)),
           drums(dates, [956 - (10.5 - i) * 8.6 for i in range(11)], 573, 14, "#55534e", "dc",
                 "".join(dates))]
    for i, (sha, (title, date)) in enumerate(commits):
        delay = (total - i * SECONDS) % total
        hidden = "" if i == 0 else ' opacity="0"'
        line = "> " + title
        out.append(f'<clipPath id="m{i}"><rect class="tw" x="44" y="592" width="{len(line) * 12.1:.0f}" '
                   f'height="28" style="animation-delay:-{delay}s;animation-timing-function:steps({len(line)})"/>'
                   f'</clipPath><g class="rc" style="animation-delay:-{delay}s"{hidden}>'
                   + text(44, 612, line, 20, "#161616", f'clip-path="url(#m{i})"') + "</g>")
    return "".join(out)


def update(svg, commits):
    block = "<!--commits-->" + render(commits) + "<!--/commits-->"
    new, found = re.subn(r"<!--commits-->.*?<!--/commits-->", lambda _: block, svg, flags=re.S)
    if found != 1:
        raise SystemExit("commit markers not found in top.svg")
    return new


if __name__ == "__main__":
    latest, line = pick(fetch()), language_line(fetch_languages())
    svg = FILE.read_text(encoding="utf-8")
    if latest:
        svg = update(svg, latest)
    if line:
        svg = update_languages(svg, line)
    FILE.write_text(svg, encoding="utf-8")
