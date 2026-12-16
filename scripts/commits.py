"""Writes your latest real public commits into assets/top.svg."""
import datetime
import json
import os
import re
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path

USER = "barathsuresh"
COUNT, SECONDS = 5, 4
FILE = Path(__file__).resolve().parent.parent / "assets" / "top.svg"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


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


def render(commits):
    total = len(commits) * SECONDS
    css = ""
    if len(commits) > 1:
        css = ("<style>@media (prefers-reduced-motion:no-preference){"
               f".rc{{animation:rc {total}s steps(1) infinite}}}}"
               f"@keyframes rc{{0%{{opacity:1}}{100 / len(commits):.3f}%{{opacity:0}}}}</style>")
    out = [css, text(44, 573, "commit", 22, "#55534e")]
    for i, (sha, (title, date)) in enumerate(commits):
        delay = (total - i * SECONDS) % total
        hidden = "" if i == 0 else ' opacity="0"'
        out.append(f'<g class="rc" style="animation-delay:-{delay}s"{hidden}>'
                   + text(146, 573, sha, 22, "#161616", 'textLength="640" lengthAdjust="spacingAndGlyphs"')
                   + text(956, 573, date, 14, "#55534e", 'text-anchor="end"')
                   + text(44, 612, "> " + title, 20, "#161616") + "</g>")
    return "".join(out)


def update(svg, commits):
    block = "<!--commits-->" + render(commits) + "<!--/commits-->"
    new, found = re.subn(r"<!--commits-->.*?<!--/commits-->", lambda _: block, svg, flags=re.S)
    if found != 1:
        raise SystemExit("commit markers not found in top.svg")
    return new


if __name__ == "__main__":
    latest = pick(fetch())
    if latest:
        FILE.write_text(update(FILE.read_text(encoding="utf-8"), latest), encoding="utf-8")
