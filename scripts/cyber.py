"""Adds the cyberpunk HUD layer to the card and link buttons. Run by hand; safe to run twice."""
import random
import re
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
CYAN, RED, YELLOW, INK = "#00b8d9", "#ff003c", "#fcee0a", "#161616"
BUTTONS = ["linkedin", "portfolio", "email", "instagram"]


def brackets(x, y, w, h, size, first=CYAN, second=RED, width=3):
    return (f'<path d="M{x} {y + size}V{y}H{x + size}M{x + w - size} {y}H{x + w}V{y + size}" '
            f'fill="none" stroke="{first}" stroke-width="{width}"/>'
            f'<path d="M{x} {y + h - size}V{y + h}H{x + size}M{x + w - size} {y + h}H{x + w}V{y + h - size}" '
            f'fill="none" stroke="{second}" stroke-width="{width}"/>')


def title_ghosts(svg):
    """Color copies of the three headings, placed beside each heading so they share its position."""
    for word in ["REPUBLIC OF CODE", "JOURNEY STAMPS", "ENDORSEMENTS"]:
        found = re.search(rf"<text [^>]*>{word}</text>", svg)
        if not found:
            raise SystemExit(word + " not found in top.svg")
        copies = "".join(
            f'<g class="{kind}" opacity="0">'
            + found[0].replace(f'fill="{INK}"', f'fill="{color}"') + "</g>"
            for kind, color in (("hc", CYAN), ("hr", RED)))
        svg = svg[:found.end()] + "<!--heading-->" + copies + "<!--/heading-->" + svg[found.end():]
    return svg


LABELS = ["LANGUAGES", "BACKEND", "DATA", "CLOUD", "AI", "APPS", "MOST USED"]


def scramble(svg, label, index):
    """The label breaks into gibberish, then decodes left to right, on its own random timing."""
    rng = random.Random(label)  # same label gives the same file
    loop, frames, step = rng.uniform(12, 22), 6, 0.15
    delay = -rng.uniform(0, loop)
    first = (loop - frames * step) / loop * 100
    found = re.search(rf"<text [^>]*>{label}</text>", svg)
    run = f"{loop:.2f}s steps(1) {delay:.2f}s infinite"
    css = (f".o{index}{{animation:o{index} {run}}}"
           f"@keyframes o{index}{{0%,100%{{opacity:1}}{first:.3f}%{{opacity:0}}}}")
    copies = ""
    for f in range(frames):
        solved = f * len(label) // frames
        word = label[:solved] + "".join(
            " " if c == " " else rng.choice("ABCDEFGHKMNPRSTXZ0123456789#$%&/<>[]=+*") for c in label[solved:])
        start = first + f * step / loop * 100
        stop = first + (f + 1) * step / loop * 100
        name = f"o{index}f{f}"
        css += (f".{name}{{animation:{name} {run}}}@keyframes {name}{{0%{{opacity:0}}{start:.3f}%{{opacity:1}}"
                + (f"{stop:.3f}%{{opacity:0}}" if f < frames - 1 else "") + "100%{opacity:0}}")
        color = (CYAN, RED, INK)[f % 3]
        frame = found[0].replace('fill="#55534e"', f'fill="{color}"').replace(f">{label}<", f">{escape(word)}<")
        copies += f'<g class="{name}" opacity="0">{frame}</g>'
    return css, (svg[:found.start()] + f'<!--scr--><g class="o{index}"><!--/scr-->' + found[0]
                 + "<!--scr--></g>" + copies + "<!--/scr-->" + svg[found.end():])


def endorsements(svg):
    """Skill labels scramble and decode now and then."""
    css = ""
    for i, label in enumerate(LABELS):
        if not re.search(rf"<text [^>]*>{label}</text>", svg):
            raise SystemExit(label + " not found in top.svg")
        frames_css, svg = scramble(svg, label, i)
        css += frames_css
    end = svg.rindex("</svg>")
    return (svg[:end] + f"<!--typecss--><style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
            + "<!--/typecss-->" + svg[end:])


def card(svg):
    css = (".hc{animation:hc 5s steps(1) infinite}@keyframes hc{0%,100%{opacity:0}"
           "60%{opacity:.9;transform:translate(-6px,0)}63%{opacity:.7;transform:translate(4px,-1px)}"
           "66%{opacity:0}90%{opacity:.8;transform:translate(-3px,1px)}93%{opacity:0}}"
           ".hr{animation:hr 5s steps(1) infinite}@keyframes hr{0%,100%{opacity:0}"
           "60%{opacity:.9;transform:translate(6px,0)}63%{opacity:.7;transform:translate(-4px,1px)}"
           "66%{opacity:0}90%{opacity:.8;transform:translate(3px,-1px)}93%{opacity:0}}")
    out = f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
    for y, h in ((16, 580), (612, 308), (936, 374)):  # the three panels
        out += brackets(20, y + 4, 960, h - 8, 34)
    # photo: target frame and scan line
    out += brackets(38, 90, 272, 346, 26, YELLOW, YELLOW, 4)
    out += brackets(768, 220, 196, 222, 18, CYAN, RED, 2)
    # commit band: warning edge and data ticks
    out += f'<rect x="16" y="448" width="10" height="96" fill="{YELLOW}"/>'
    out += "".join(f'<path d="M16 {y}l10 -8v6l-10 8z" fill="{INK}"/>' for y in range(458, 545, 16))
    out += (f'<rect x="16" y="446" width="968" height="2" fill="{CYAN}"/>'
            f'<rect x="16" y="544" width="968" height="2" fill="{RED}"/>'
            f'<rect x="130" y="470" width="7" height="18" fill="{RED}"/>')
    return out


def button(index):
    """The four buttons form one boarding pass, so lines join and brackets sit on the outer ends."""
    x = index * 250
    left, right = (28 if index == 0 else x), (972 if index == 3 else x + 250)
    out = f'<rect x="{left}" y="1371" width="{right - left}" height="3" fill="{YELLOW}"/>'
    if index == 0:
        out += f'<path d="M36 1340H20V1362" fill="none" stroke="{CYAN}" stroke-width="3"/>'
        out += f'<path d="M20 1434V1456H36" fill="none" stroke="{RED}" stroke-width="3"/>'
    if index == 3:
        out += f'<path d="M964 1340H980V1362" fill="none" stroke="{CYAN}" stroke-width="3"/>'
        out += f'<path d="M980 1434V1456H964" fill="none" stroke="{RED}" stroke-width="3"/>'
        out += f'<rect x="958" y="1355" width="7" height="9" fill="{YELLOW}"/>'
    return out


def align_stamps(svg):
    """Equal gaps between the four journey stamps, all on one center line."""
    for tilt, x in (("-11", 142), ("6", 376), ("-4", 626), ("9", 858)):
        svg, found = re.subn(rf'translate\(\d+ \d+\) rotate\({tilt}\)', f"translate({x} 877) rotate({tilt})", svg)
        if found != 1:
            raise SystemExit("journey stamp not found in top.svg")
    return svg


def write(path, layer):
    svg = path.read_text(encoding="utf-8")
    svg = re.sub(r"<!--cyber-->.*?<!--/cyber-->", "", svg, flags=re.S)
    if path.name == "top.svg":
        svg = re.sub(r"<!--heading-->.*?<!--/heading-->", "", svg, flags=re.S)
        svg = re.sub(r"<!--(typecss|scr)-->.*?<!--/\1-->", "", svg, flags=re.S)
        svg = endorsements(title_ghosts(align_stamps(svg)))
    block = "<!--cyber-->" + layer(svg) + "<!--/cyber-->"
    end = svg.rindex("</svg>")
    path.write_text(svg[:end] + block + svg[end:], encoding="utf-8")


if __name__ == "__main__":
    write(ASSETS / "top.svg", card)
    for i, name in enumerate(BUTTONS):
        write(ASSETS / f"{name}.svg", lambda _, i=i: button(i))
