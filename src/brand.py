"""Brand assets for the California Consumer Protection Attorneys Association (CCPAA).

The mark is California (U.S. Census outline via us-atlas, public domain) with a poppy
star on Sacramento. The wordmark is Newsreader (roman and italic), shaped with HarfBuzz
and converted to outlines so the logo files never depend on a web font.

Version 2: midnight, ivory, and gold.
"""
import io
import json
import math
import re
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from shapely.geometry import Polygon, MultiPolygon

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
CA = json.loads((SRC / "california.json").read_text())
FONTS = {"roman": ROOT / "site/assets/fonts/newsreader.woff2",
         "italic": ROOT / "site/assets/fonts/newsreader-italic.woff2"}

NIGHT = "#0b1322"
IVORY = "#efe8da"
GOLD = "#c9a86c"
INK = "#0e1626"
POPPY = "#e4572e"
SAC = CA["sacramento"]


def star(cx, cy, r, inner=0.42, points=5, rot=-90):
    pts = []
    for i in range(points * 2):
        rr = r if i % 2 == 0 else r * inner
        a = math.radians(rot + i * 180 / points)
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return "M" + "L".join(pts) + "Z"


STAR = star(SAC[0], SAC[1], 25)
HALO = (SAC[0], SAC[1], 31)


def mark_svg(field=IVORY, label="", cls=""):
    """The mark: the California outline, plain."""
    c = f' class="{cls}"' if cls else ""
    a = f' role="img" aria-label="{label}"' if label else ' aria-hidden="true"'
    return f'<svg{c} viewBox="0 0 400 460"{a}><path fill="{field}" d="{CA["mainland"]}"/></svg>'


# ---------------------------------------------------------------- contour microprint

LAWS = ["Song-Beverly Consumer Warranty Act", "Consumers Legal Remedies Act", "Unfair Competition Law",
        "False Advertising Law", "Rosenthal Fair Debt Collection Practices Act", "Tanner Consumer Protection Act",
        "Automobile Sales Finance Act", "CARS Act", "Honest Pricing Law", "Automatic Renewal Law",
        "Consumer Credit Reporting Agencies Act", "Consumer Financial Protection Law",
        "Fair Debt Buying Practices Act", "Debt Collection Licensing Act"]

_pts = [tuple(map(float, p)) for p in re.findall(r"(-?[\d.]+),(-?[\d.]+)", CA["mainland"])]
STATE = Polygon(_pts).buffer(0)


def rings(step=6.2, first=3.2, min_area=120):
    """Inset outlines of the state, outermost first: list of (path d, length)."""
    out, d = [], first
    while True:
        g = STATE.buffer(-d, join_style=1).simplify(0.6)
        if g.is_empty:
            break
        for p in (list(g.geoms) if isinstance(g, MultiPolygon) else [g]):
            if p.area >= min_area:
                c = list(p.exterior.coords)
                out.append(("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in c) + "Z", p.exterior.length))
        d += step
    return out


_FONT64 = None


def _microfont():
    """Schibsted Grotesk at weight 500, cut down to the characters in the law names, as base64 WOFF2."""
    global _FONT64
    if _FONT64 is None:
        import base64
        from fontTools import subset
        f = TTFont(str(ROOT / "site/assets/fonts/schibsted-grotesk.woff2"))
        f = instancer.instantiateVariableFont(f, {"wght": 500})
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern"]
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(LAWS) + "\u2002\u2022 ")
        sub.subset(f)
        buf = io.BytesIO()
        f.flavor = "woff2"
        f.save(buf)
        _FONT64 = base64.b64encode(buf.getvalue()).decode()
    return _FONT64


PARALLELS = json.loads((SRC / "california-parallels.json").read_text())
CITIES = PARALLELS["cities"]


def _inset_path(d=1.3):
    g = STATE.buffer(-d, join_style=1)
    g = max(g.geoms, key=lambda q: q.area) if isinstance(g, MultiPolygon) else g
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in g.exterior.coords) + "Z"


def rings_static_svg(color="#d6b880", opacity=0.66, coast=True, ghost=False, seed=11):
    """The microprint state as a standalone SVG file, used as an image so it is drawn once.

    Each line of type runs west to east along a line of latitude in the map's own projection,
    so every line reads the same way and the spacing is even from top to bottom."""
    import random
    rng = random.Random(seed)
    defs, texts = [], []
    for i, par in enumerate(PARALLELS["parallels"]):
        names = LAWS[:]
        rng.shuffle(names)
        seq = "\u2002\u2022\u2002".join(names) + "\u2002\u2022\u2002"
        reps = int(560 / (len(seq) * 2.3)) + 2
        defs.append(f'<path id="p{i}" d="{par["d"]}"/>')
        texts.append(f'<text><textPath href="#p{i}" startOffset="-{rng.randint(0, 320)}">{seq * reps}</textPath></text>')
    font = f"<style>@font-face{{font-family:M;src:url(data:font/woff2;base64,{_microfont()}) format('woff2')}}</style>"
    g = f'<path d="{CA["full"]}" fill="#c9a86c" fill-opacity=".035"/>' if ghost else ""
    c = f'<path d="{CA["full"]}" fill="none" stroke="#c9a86c" stroke-width=".7" opacity="{opacity}"/>' if coast else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -4 412 468" width="412" height="468">{font}'
            f'<defs>{"".join(defs)}<clipPath id="c"><path d="{_inset_path()}"/></clipPath></defs>{g}'
            f'<g clip-path="url(#c)" fill="{color}" fill-opacity="{opacity}" font-family="M, Arial, sans-serif" font-size="5.1" letter-spacing=".12">{"".join(texts)}</g>'
            f'{c}</svg>\n')


# ---------------------------------------------------------------- lettering

_cache = {}


def _instance(style, weight, opsz):
    key = (style, weight, opsz)
    if key not in _cache:
        f = TTFont(str(FONTS[style]))
        inst = instancer.instantiateVariableFont(f, {"wght": weight, "opsz": opsz})
        buf = io.BytesIO()
        inst.flavor = None
        inst.save(buf)
        data = buf.getvalue()
        _cache[key] = (TTFont(io.BytesIO(data)), hb.Font(hb.Face(data)))
    return _cache[key]


def text_path(text, size, x, baseline, style="roman", weight=400, opsz=36, tracking=0.0):
    """Outline `text` at font-size `size`, left edge at x, on `baseline`. Returns (d, advance)."""
    tt, hbfont = _instance(style, weight, opsz)
    upem = tt["head"].unitsPerEm
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbfont, buf, {"kern": True, "liga": True})
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    s = size / upem
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    pen_x = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        t = TransformPen(pen, (s, 0, 0, -s, x + (pen_x + pos.x_offset) * s, baseline - pos.y_offset * s))
        gs[order[info.codepoint]].draw(t)
        pen_x += pos.x_advance + tracking * upem / 1000
    return pen.getCommands(), pen_x * s


LINE1 = "California Consumer Protection"
LINE2 = "Attorneys Association"
FULL = "California Consumer Protection Attorneys Association"


def outline(text, size, x, baseline, style="roman", weight=400, opsz=36, tracking=0.0, adjust=None):
    """Like text_path, but also returns the ink bounds (xmin, ymin, xmax, ymax).
    adjust maps a glyph index to extra space in px after that glyph."""
    from fontTools.pens.boundsPen import BoundsPen
    tt, hbfont = _instance(style, weight, opsz)
    upem = tt["head"].unitsPerEm
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbfont, buf, {"kern": True, "liga": True})
    gs, order = tt.getGlyphSet(), tt.getGlyphOrder()
    s = size / upem
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    bp = BoundsPen(gs)
    pen_x = 0.0
    for i, (info, pos) in enumerate(zip(buf.glyph_infos, buf.glyph_positions)):
        m = (s, 0, 0, -s, x + (pen_x + pos.x_offset) * s, baseline - pos.y_offset * s)
        gs[order[info.codepoint]].draw(TransformPen(pen, m))
        gs[order[info.codepoint]].draw(TransformPen(bp, m))
        pen_x += pos.x_advance + tracking * upem / 1000
        if adjust and i in adjust:
            pen_x += adjust[i] / s
    return pen.getCommands(), bp.bounds


# ---------------------------------------------------------------- the logo
# CCPAA in heavy Newsreader, set tight, with a gold rule and the full name underneath.

def _ccpaa(size=100):
    """CCPAA outline with its top-left ink corner at (0, 0). Returns (d, width, cap height)."""
    d, (x0, y0, x1, y1) = outline("CCPAA", size, 0, size, "roman", 760, 72, tracking=-14, adjust={3: -size * 0.03})
    return d, (x0, y0), x1 - x0, y1 - y0


def wordmark_svg(fill=IVORY, rule=GOLD, cls="", label=""):
    """CCPAA with its gold rule, for the site header. viewBox is tight to the ink."""
    d, (x0, y0), w, h = _ccpaa()
    gap, thick = 12.0, 3.2
    rh = h + gap + thick
    a = f' role="img" aria-label="{label}"' if label else ' aria-hidden="true"'
    c = f' class="{cls}"' if cls else ""
    return (f'<svg{c} viewBox="0 0 {w:.1f} {rh:.1f}"{a}>'
            f'<path transform="translate({-x0:.2f} {-y0:.2f})" fill="{fill}" d="{d}"/>'
            f'<rect x="0" y="{h + gap:.2f}" width="{w:.2f}" height="{thick}" fill="{rule}"/></svg>')


def lockup_svg(theme="dark", cls="", standalone=True):
    """The full logo, stacked: CCPAA, a gold rule, and the full name set to the same width."""
    if theme == "dark":
        ink, sub = IVORY, "#c9c2b3"
    else:
        ink, sub = INK, "#4b5566"
    d, (x0, y0), w, h = _ccpaa()
    gap, thick, gap2 = 13.0, 2.0, 12.0
    nd, (nx0, ny0, nx1, ny1) = outline(FULL, 20, 0, 0, "roman", 600, 18, tracking=4)
    k = w / (nx1 - nx0)
    name_top = h + gap + thick + gap2
    name_h = (ny1 - ny0) * k
    total = name_top + name_h + 1
    head = ('<svg xmlns="http://www.w3.org/2000/svg" ' if standalone else "<svg ")
    c = f'class="{cls}" ' if cls else ""
    return (f'{head}{c}viewBox="0 0 {w:.1f} {total:.1f}" role="img" aria-label="{FULL}">'
            + (f"<title>{FULL}</title>" if standalone else "")
            + f'<path transform="translate({-x0:.2f} {-y0:.2f})" fill="{ink}" d="{d}"/>'
            f'<rect x="0" y="{h + gap:.2f}" width="{w:.2f}" height="{thick}" fill="{GOLD}"/>'
            f'<path transform="translate(0 {name_top:.2f}) scale({k:.4f}) translate({-nx0:.2f} {-ny0:.2f})" fill="{sub}" d="{nd}"/>'
            "</svg>" + ("\n" if standalone else ""))


def favicon_svg(radius=104):
    """CC on a night tile."""
    d, (x0, y0, x1, y1) = outline("CC", 100, 0, 0, "roman", 760, 72, tracking=-30)
    w, h = x1 - x0, y1 - y0
    k = 340 / w
    tx = (512 - w * k) / 2 - x0 * k
    ty = (512 - h * k) / 2 - y0 * k
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
            f'<rect width="512" height="512" rx="{radius}" fill="{NIGHT}"/>'
            f'<path transform="translate({tx:.2f} {ty:.2f}) scale({k:.4f})" fill="{IVORY}" d="{d}"/></svg>\n')


def build(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    (out / "logo.svg").write_text(lockup_svg("light"))
    (out / "logo-reversed.svg").write_text(lockup_svg("dark"))
    (out / "mark.svg").write_text(wordmark_svg(INK, GOLD).replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1) + "\n")
    (out / "favicon.svg").write_text(favicon_svg())
    (out / "state-microprint.svg").write_text(rings_static_svg())
    (out / "hero-microprint.svg").write_text(rings_static_svg(coast=False, ghost=True, seed=1970))
    (out / "hero-microprint-lit.svg").write_text(rings_static_svg(color="#fff3da", opacity=1, coast=False, seed=1970))


if __name__ == "__main__":
    build(ROOT / "site/assets/img")
    print("brand assets written")
