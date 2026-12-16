"""Rebuilds the glitching ASCII face and signature in assets/top.svg. Run by hand; needs Pillow."""
import base64
import io
import random
import re
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance

FILE = Path(__file__).resolve().parent.parent / "assets" / "top.svg"
COLS, ROWS = 76, 54
LEFT, TOP, WIDTH, HEIGHT, SIZE = 776.0, 229.0, 180.0, 208.0, 4.2
CROP = (82, 50, 326, 332)  # head and collar in the photo
LIP = (180, 222, 236, 241)  # mustache area in the photo, lightened
# brows, eyes, nose and mouth in the photo, drawn darker so they read at small size
FEATURES = [(158, 168, 193, 176), (219, 168, 256, 176), (163, 178, 189, 188),
            (222, 178, 248, 188), (194, 212, 222, 219), (190, 241, 226, 247)]
RAMP = " .:-=+*#%@"  # light to dark
CYAN, RED, YELLOW, INK = "#00e5ff", "#ff003c", "#fcee0a", "#161616"
BURSTS = [(28, 46), (68, 74), (88, 96)]  # percent of each loop that glitches
LOOP = 4  # seconds


def shade(svg):
    data = re.search(r"data:image/jpeg;base64,([A-Za-z0-9+/=]+)", svg)[1]
    photo = Image.open(io.BytesIO(base64.b64decode(data))).convert("L")
    backdrop = photo.crop(CROP).resize((COLS, ROWS), Image.LANCZOS).point(lambda v: 255 if v > 196 else 0)
    mask = Image.new("L", photo.size, 0)
    ImageDraw.Draw(mask).ellipse(LIP, fill=150)
    lighter = photo.point(lambda v: min(255, int(v * 1.5 + 25)))
    soft = Image.composite(lighter, photo, mask.filter(ImageFilter.GaussianBlur(5)))
    face = soft.crop(CROP).filter(ImageFilter.UnsharpMask(radius=3, percent=220))
    face = ImageOps.autocontrast(face.resize((COLS, ROWS), Image.LANCZOS), cutoff=1)
    face = ImageEnhance.Sharpness(face).enhance(1.4).point(lambda v: min(v, 240))
    face.paste(255, mask=backdrop)
    lines = Image.new("L", photo.size, 0)
    draw = ImageDraw.Draw(lines)
    for x0, y0, x1, y1 in FEATURES:
        draw.line([(x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2)], fill=255, width=max(4, (y1 - y0) // 2 + 2))
    lines = lines.crop(CROP).resize((COLS, ROWS), Image.LANCZOS)
    face.paste(20, mask=lines.point(lambda v: int(v * 0.85)))
    return face


def char(value):
    if value > 250:  # plain background
        return " "
    darkness = max(0, 1 - value / 240) ** 1.5
    return RAMP[1 + min(len(RAMP) - 2, int(darkness * (len(RAMP) - 1)))]


def ascii_rows(image):
    rows = []
    for n in range(ROWS):
        line = "".join(char(image.getpixel((c, n))) for c in range(COLS))
        used = [c for c, ch in enumerate(line) if ch != " "]
        if used:
            xs = " ".join(f"{LEFT + c * WIDTH / COLS:.1f}" for c in used)
            rows.append(f'<text x="{xs}" y="{TOP + n * HEIGHT / ROWS:.1f}">'
                        + escape("".join(line[c] for c in used)) + "</text>")
    return "".join(rows)


def keyframes(name, rng, frame, rest):
    """Hold still, then jump to a new random frame every few percent during each burst."""
    body = f"0%{{{rest}}}"
    for start, end in BURSTS:
        for percent in range(start, end, 2):
            body += f"{percent}%{{{frame(rng)}}}"
        body += f"{end}%{{{rest}}}"
    return f"@keyframes {name}{{{body}100%{{{rest}}}}}"


def glitch(name, source, box, cuts, reach, delay, seed):
    """Draws `source` as horizontal slices that tear apart, with color ghosts and bars."""
    rng = random.Random(seed)
    x, y, width, height = box
    edges = [y + height * f for f in [0, *cuts, 1]]
    css, clips, body = "", "", ""
    run = f"{{animation:%s {LOOP}s steps(1) {delay}s infinite}}"

    def layer(kind, rest, frame, inner):
        nonlocal css
        key = f"{name}{kind}"
        css += f".{key}" + run % key + keyframes(key, rng, frame, rest)
        return f'<g class="{key}"{" opacity=" + chr(34) + "0" + chr(34) if "opacity:0" in rest else ""}>{inner}</g>'

    still = "transform:translate(0px,0px)"
    for kind, color, side in (("c", CYAN, -1), ("r", RED, 1)):
        body += layer(kind, f"{still};opacity:0",
                      lambda r, side=side: f"transform:translate({side * r.uniform(.4, 1) * reach:.1f}px,"
                                           f"{r.uniform(-2, 2):.1f}px);opacity:{r.choice([.95, .8, .55])}",
                      f'<use href="#{name}src" fill="{color}"/>')
    for i, (top, bottom) in enumerate(zip(edges, edges[1:])):
        clips += (f'<clipPath id="{name}k{i}"><rect x="{x - 60}" y="{top:.1f}" width="{width + 120}" '
                  f'height="{bottom - top:.1f}"/></clipPath>')
        slice_ = f'<g clip-path="url(#{name}k{i})"><use href="#{name}src" fill="{INK}"/></g>'
        body += layer(f"s{i}", still,
                      lambda r: f"transform:translate({r.choice([0, 0, -1, 1, .5, -.5]) * reach * 1.6:.1f}px,0px)",
                      slice_)
    for i, color in enumerate((YELLOW, CYAN, RED, YELLOW)):
        body += layer(f"b{i}", f"{still};opacity:0",
                      lambda r: f"transform:translate({r.uniform(-20, 20):.0f}px,{r.uniform(0, height):.0f}px);"
                                f"opacity:{r.choice([0, 1, .85])}",
                      f'<rect x="{x + rng.uniform(0, width * .5):.0f}" y="{y}" '
                      f'width="{rng.uniform(width * .25, width * .6):.0f}" '
                      f'height="{rng.choice([2, 3, 5])}" fill="{color}"/>')
    return (f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
            f'<defs><g id="{name}src">{source}</g>{clips}</defs>{body}')


def build_face(image):
    font = f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="{SIZE}" font-weight="800"'
    block = glitch("face", f"<g {font}>{ascii_rows(image)}</g>", (LEFT, TOP - 6, WIDTH, HEIGHT + 6),
                   [.14, .2, .37, .42, .63, .74], 11, 0, 1)
    return f"<!--ascii-->{block}<!--/ascii-->"


def build_signature(text):
    source = text.replace(f' fill="{INK}"', "")
    block = glitch("sign", source, (626, 168, 210, 46), [.38, .55, .72], 9, -1.3, 2)
    return f"<!--sig-->{block}<!--/sig-->"


def replace(svg, pattern, block, what):
    svg, found = re.subn(pattern, lambda _: block, svg, flags=re.S)
    if found != 1:
        raise SystemExit(what + " not found in top.svg")
    return svg


def update(svg):
    svg = replace(svg, r"<!--ascii-->.*?<!--/ascii-->", build_face(shade(svg)), "ascii markers")
    word = r'<text x="626" y="200"[^>]*>[^<]*</text>'
    text = re.search(word, svg)
    if not text:
        raise SystemExit("signature not found in top.svg")
    old = r"<!--sig-->.*?<!--/sig-->" if "<!--sig-->" in svg else word
    return replace(svg, old, build_signature(text[0]), "signature")


if __name__ == "__main__":
    FILE.write_text(update(FILE.read_text(encoding="utf-8")), encoding="utf-8")
