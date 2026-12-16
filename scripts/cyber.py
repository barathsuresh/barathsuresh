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


def stamp_ghosts(svg):
    """Color copies of the current (Tempe) stamp, flickering in time with the headings."""
    start = svg.index('<g transform="translate(858 877)')
    depth = 0
    for tag in re.finditer(r"<g\b[^>]*?(/?)>|</g>", svg[start:]):
        depth += -1 if tag[0] == "</g>" else (0 if tag[1] else 1)
        if depth == 0:
            break
    stamp = svg[start:start + tag.end()]
    copies = "".join(
        f'<g class="{kind}" opacity="0">' + stamp.replace(INK, color).replace(' filter="url(#rough)"', "") + "</g>"
        for kind, color in (("hc", CYAN), ("hr", RED)))
    end = start + tag.end()
    return svg[:end] + "<!--heading-->" + copies + "<!--/heading-->" + svg[end:]


def write_signature(svg):
    """Reveals the signature left to right like a pen stroke, every 9 seconds."""
    block = re.search(r"<!--sig-->.*?<!--/sig-->", svg, re.S)
    if not block:
        raise SystemExit("signature markers not found in top.svg")
    css = (".pen{animation:pen 9s linear infinite;transform-origin:612px 0}"
           "@keyframes pen{0%{transform:scaleX(0)}22%,100%{transform:scaleX(1)}}")
    return (svg[:block.start()]
            + f"<!--pen--><style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
            + '<clipPath id="pen"><rect class="pen" x="612" y="150" width="260" height="66"/></clipPath>'
            + '<g clip-path="url(#pen)"><!--/pen-->' + block[0] + "<!--pen--></g><!--/pen-->" + svg[block.end():])


LABELS = ["LANGUAGES", "BACKEND", "DATA", "CLOUD", "AI", "APPS", "MOST USED"]
TYPE_LOOP = 14  # seconds


def scramble(svg, label, index):
    """The label breaks into gibberish, then decodes left to right, on its own random timing."""
    rng = random.Random(label)  # same label gives the same file
    loop, frames, step = rng.uniform(6, 13), 10, 0.14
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
    """Skill rows type in one after another; their labels scramble and decode at random."""
    css, clips = "", ""
    for i, label in enumerate(LABELS):
        found = re.search(rf"<text [^>]*>{label}</text>", svg)
        if not found:
            raise SystemExit(label + " not found in top.svg")
        y = int(re.search(r' y="(\d+)"', found[0])[1])
        if label == "MOST USED":
            start, end = svg.index("<!--langs-->"), svg.index("<!--/langs-->") + len("<!--/langs-->")
            if start < found.end():
                raise SystemExit("MOST USED label must sit before the langs markers")
            width, steps = 760, 60
        else:
            value = re.compile(rf'<text x="200" y="{y}"[^>]*>([^<]*)</text>').search(svg)
            start, end = value.span()
            steps = len(value[1])
            width = round(steps * 10.3 + 6)
        begin = i * 0.45 / TYPE_LOOP * 100
        done = (i * 0.45 + 0.7) / TYPE_LOOP * 100
        css += (f".t{i}{{animation:t{i} {TYPE_LOOP}s linear infinite;transform-origin:200px 0}}"
                f"@keyframes t{i}{{0%,{begin:.2f}%{{transform:scaleX(0);animation-timing-function:steps({steps})}}"
                f"{done:.2f}%,100%{{transform:scaleX(1)}}}}")
        clips += f'<clipPath id="t{i}"><rect class="t{i}" x="200" y="{y - 17}" width="{width}" height="23"/></clipPath>'
        svg = (svg[:start] + f'<!--type--><g clip-path="url(#t{i})"><!--/type-->' + svg[start:end]
               + "<!--type--></g><!--/type-->" + svg[end:])
        frames_css, svg = scramble(svg, label, i)
        css += frames_css
    end = svg.rindex("</svg>")
    return (svg[:end] + f"<!--typecss--><style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
            + clips + "<!--/typecss-->" + svg[end:])


def card(svg):
    css = (".hc{animation:hc 5s steps(1) infinite}@keyframes hc{0%,100%{opacity:0}"
           "60%{opacity:.9;transform:translate(-6px,0)}63%{opacity:.7;transform:translate(4px,-1px)}"
           "66%{opacity:0}90%{opacity:.8;transform:translate(-3px,1px)}93%{opacity:0}}"
           ".hr{animation:hr 5s steps(1) infinite}@keyframes hr{0%,100%{opacity:0}"
           "60%{opacity:.9;transform:translate(6px,0)}63%{opacity:.7;transform:translate(-4px,1px)}"
           "66%{opacity:0}90%{opacity:.8;transform:translate(3px,-1px)}93%{opacity:0}}"
           ".scan{animation:scan 3.5s linear infinite}@keyframes scan{to{transform:translateY(326px)}}"
           ".blink{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:.15}}")
    out = f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
    for y, h in ((16, 580), (612, 308), (936, 374)):  # the three panels
        out += brackets(20, y + 4, 960, h - 8, 34)
    # photo: target frame and scan line
    out += brackets(38, 90, 272, 346, 26, YELLOW, YELLOW, 4)
    out += (f'<g class="scan"><rect x="45" y="97" width="258" height="6" fill="{CYAN}" opacity=".28"/>'
            f'<rect x="45" y="103" width="258" height="1.5" fill="{CYAN}" opacity=".9"/></g>')
    out += brackets(768, 220, 196, 222, 18, CYAN, RED, 2)
    # commit band: warning edge and data ticks
    out += f'<rect x="16" y="448" width="10" height="96" fill="{YELLOW}"/>'
    out += "".join(f'<path d="M16 {y}l10 -8v6l-10 8z" fill="{INK}"/>' for y in range(458, 545, 16))
    out += (f'<rect x="16" y="446" width="968" height="2" fill="{CYAN}"/>'
            f'<rect x="16" y="544" width="968" height="2" fill="{RED}"/>'
            f'<rect class="blink" x="130" y="470" width="7" height="18" fill="{RED}"/>')
    return out


def button(index):
    """The four buttons form one boarding pass, so lines join and brackets sit on the outer ends."""
    x = index * 250
    left, right = (28 if index == 0 else x), (972 if index == 3 else x + 250)
    css = (".blink{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:.15}}"
           ".laser{animation:laser 2.4s ease-in-out infinite alternate}"
           "@keyframes laser{0%{opacity:.9;transform:translateX(0)}100%{opacity:.9;transform:translateX(168px)}}")
    out = (f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
           f'<rect x="{left}" y="1371" width="{right - left}" height="3" fill="{YELLOW}"/>')
    if index == 0:
        out += f'<path d="M36 1340H20V1362" fill="none" stroke="{CYAN}" stroke-width="3"/>'
        out += f'<path d="M20 1434V1456H36" fill="none" stroke="{RED}" stroke-width="3"/>'
    if index == 3:
        out += f'<path d="M964 1340H980V1362" fill="none" stroke="{CYAN}" stroke-width="3"/>'
        out += f'<path d="M980 1434V1456H964" fill="none" stroke="{RED}" stroke-width="3"/>'
        out += f'<rect class="blink" x="958" y="1355" width="7" height="9" fill="{YELLOW}"/>'
    bars = (46, 270, 520, 770)[index]
    out += (f'<g class="laser" opacity="0" style="animation-delay:-{index * .6}s">'
            f'<rect x="{bars - 3}" y="1422" width="8" height="24" fill="{RED}" opacity=".25"/>'
            f'<rect x="{bars}" y="1422" width="2" height="24" fill="{RED}"/></g>')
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
        svg = re.sub(r"<!--pen-->.*?<!--/pen-->", "", svg, flags=re.S)
        svg = re.sub(r"<!--(type|typecss|scr)-->.*?<!--/\1-->", "", svg, flags=re.S)
        svg = endorsements(write_signature(stamp_ghosts(title_ghosts(align_stamps(svg)))))
    block = "<!--cyber-->" + layer(svg) + "<!--/cyber-->"
    end = svg.rindex("</svg>")
    path.write_text(svg[:end] + block + svg[end:], encoding="utf-8")


if __name__ == "__main__":
    write(ASSETS / "top.svg", card)
    for i, name in enumerate(BUTTONS):
        write(ASSETS / f"{name}.svg", lambda _, i=i: button(i))
