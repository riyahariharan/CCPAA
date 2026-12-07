"""Logo concept sheet for the CCPAA. Draws four directions in Newsreader and writes
screenshots/2026-12-01-ccpaa-logo-concepts.html (screenshot it with Playwright).

Nothing here touches the live site files."""
import re
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import brand  # noqa: E402

NIGHT, IVORY, GOLD, INK = brand.NIGHT, brand.IVORY, brand.GOLD, brand.INK
WHITE = "#f8fafc"
MUTED_D, MUTED_L = "#b9b2a4", "#5b6474"
STATE = brand.CA["mainland"]


def type_path(text, size, x, baseline, weight=700, opsz=72, style="roman", tracking=0.0, adjust=None):
    """Outline text. adjust maps glyph index to extra advance in px (applied after that glyph).
    Returns (d, (xmin, ymin, xmax, ymax), advance)."""
    tt, hbfont = brand._instance(style, weight, opsz)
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
        g = gs[order[info.codepoint]]
        g.draw(TransformPen(pen, m))
        g.draw(TransformPen(bp, m))
        pen_x += pos.x_advance + tracking * upem / 1000
        if adjust and i in adjust:
            pen_x += adjust[i] / s
    return pen.getCommands(), bp.bounds, pen_x * s


def name_lines(x, top, size, ink, muted, weight=600):
    """The full name in two roman lines. Returns (svg, width, height)."""
    b1 = top + size * 0.74
    b2 = b1 + size * 1.08
    d1, _, w1 = type_path("California Consumer Protection", size, x, b1, weight, 36, tracking=-4)
    d2, _, w2 = type_path("Attorneys Association", size, x, b2, weight - 100, 36, tracking=-2)
    return (f'<path fill="{ink}" d="{d1}"/><path fill="{muted}" d="{d2}"/>',
            max(w1, w2), b2 + size * 0.26 - top)


# ------------------------------------------------------------------ A. Section mark

def mark_section(fg=GOLD, tile=NIGHT, rule=None):
    """A bold section sign on a square tile. 100 x 100."""
    d, (x0, y0, x1, y1), _ = type_path("§", 100, 0, 0, 760, 72)
    sz = 72 / (y1 - y0)  # make the glyph 72 tall
    d, (x0, y0, x1, y1), _ = type_path("§", 100 * sz, 0, 0, 760, 72)
    dx = 50 - (x0 + x1) / 2
    dy = 50 - (y0 + y1) / 2
    r = f'<rect x="6" y="6" width="88" height="88" fill="none" stroke="{rule}" stroke-width="1.2"/>' if rule else ""
    return (f'<rect width="100" height="100" fill="{tile}"/>{r}'
            f'<path transform="translate({dx:.2f} {dy:.2f})" fill="{fg}" d="{d}"/>'), (100, 100)


# ------------------------------------------------------------------ B. C and state

def mark_c_state(c_fill=IVORY, state_fill=GOLD, sh=54, fx=0.45, fy=35 / 54):
    """A heavy Newsreader C holding California in its counter. 100 x 100.
    The counter starts about 38% across the glyph; the state's southern tail
    runs out through the opening."""
    d, (x0, y0, x1, y1), _ = type_path("C", 100, 0, 0, 800, 72)
    k = 96 / (y1 - y0)
    d, (x0, y0, x1, y1), _ = type_path("C", 100 * k, 0, 0, 800, 72)
    dx = 50 - (x0 + x1) / 2 - 4
    dy = 50 - (y0 + y1) / 2
    cl, cw = x0 + dx, x1 - x0
    s = sh / 452
    sx = cl + cw * fx
    sy = 50 - sh * fy + 1
    return (f'<path transform="translate({dx:.2f} {dy:.2f})" fill="{c_fill}" d="{d}"/>'
            f'<g transform="translate({sx:.2f} {sy:.2f}) scale({s:.4f}) translate(-4.8 -4)"><path fill="{state_fill}" d="{STATE}"/></g>'), (100, 100)


# ------------------------------------------------------------------ C. Ligature wordmark

def wordmark(ink=IVORY, rule=GOLD, sub=MUTED_D, size=100):
    """CCPAA in heavy Newsreader, the A's kerned until their feet share a serif,
    a gold rule, and the full name. Returns (svg, w, h)."""
    base = size * 0.74
    d, (x0, y0, x1, y1), _ = type_path("CCPAA", size, 0, base, 760, 72, tracking=-14, adjust={3: -size * 0.03})
    w = x1 - x0
    rule_y = base + size * 0.15
    sub_size = size * 0.128
    sd, (sx0, _, sx1, _), _ = type_path("California Consumer Protection Attorneys Association", sub_size, 0,
                                        rule_y + sub_size * 1.3, 600, 24, tracking=0)
    sw = sx1 - sx0
    k = w / sw  # set the name to the exact width of the acronym
    sub_svg = (f'<g transform="translate({x0:.2f} {rule_y + sub_size * 1.3:.2f}) scale({k:.4f}) '
               f'translate({-sx0:.2f} {-(rule_y + sub_size * 1.3):.2f})"><path fill="{sub}" d="{sd}"/></g>')
    svg = (f'<g transform="translate({-x0:.2f} {-y0 + 2:.2f})"><path fill="{ink}" d="{d}"/>'
           f'<rect x="{x0:.2f}" y="{rule_y:.2f}" width="{w:.2f}" height="{size * 0.014:.2f}" fill="{rule}"/>{sub_svg}</g>')
    h = rule_y + sub_size * 1.75 * k - y0 + 2
    return svg, w, h


def mark_cc(ink=IVORY):
    d, (x0, y0, x1, y1), _ = type_path("CC", 100, 0, 0, 760, 72, tracking=-30)
    return f'<path transform="translate({-x0:.2f} {-y0:.2f})" fill="{ink}" d="{d}"/>', (x1 - x0, y1 - y0)


# ------------------------------------------------------------------ D. State and initials

_mid = [0]


def mark_state_section(state_fill=GOLD, sec_h=150, cx=98, cy=96):
    """California with a section sign cut out of its northern half. viewBox 400 x 460."""
    _mid[0] += 1
    mid = f"cut{_mid[0]}"
    d, (x0, y0, x1, y1), _ = type_path("§", 100, 0, 0, 760, 72)
    k = sec_h / (y1 - y0)
    d, (x0, y0, x1, y1), _ = type_path("§", 100 * k, 0, 0, 760, 72)
    tx, ty = cx - (x0 + x1) / 2, cy - (y0 + y1) / 2
    return (f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="400" height="460">'
            f'<rect width="400" height="460" fill="#fff"/>'
            f'<path transform="translate({tx:.2f} {ty:.2f})" fill="#000" d="{d}"/></mask>'
            f'<path fill="{state_fill}" mask="url(#{mid})" d="{STATE}"/>'), (400, 460)


# ------------------------------------------------------------------ assembly

def svg(inner, w, h, px_h=None, cls=""):
    hh = f' height="{px_h}"' if px_h else ""
    return f'<svg class="{cls}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}"{hh}>{inner}</svg>'


def lockup(mark, mw, mh, dark=True, gap=26):
    """Mark at height 100 plus the two-line name."""
    ink, muted = (IVORY, MUTED_D) if dark else (INK, MUTED_L)
    k = 100 / mh
    w_mark = mw * k
    names, nw, nh = name_lines(w_mark + gap, 50 - 42, 36, ink, muted)
    inner = f'<g transform="scale({k:.4f})">{mark}</g>{names}'
    return inner, w_mark + gap + nw + 2, 100


def tile(mark, size, bg, pad=0.0):
    mw, mh = size
    """Mark centered on a rounded favicon tile, 100 x 100."""
    s = (100 - 2 * pad) / max(mw, mh)
    tx = (100 - mw * s) / 2
    ty = (100 - mh * s) / 2
    return (f'<rect width="100" height="100" rx="20" fill="{bg}"/>'
            f'<g transform="translate({tx:.2f} {ty:.2f}) scale({s:.4f})">{mark}</g>'), (100, 100)


def concept(key, title, note, dark_lockup, light_lockup, fav):
    favs = "".join(svg(fav[0], *fav[1], px_h=p, cls="fav") for p in (16, 32, 64))
    return f'''
<section class="concept">
  <header><span class="key">{key}</span><h2>{title}</h2><p>{note}</p></header>
  <div class="row">
    <div class="panel night">{svg(dark_lockup[0], dark_lockup[1], dark_lockup[2], px_h=dark_lockup[3])}</div>
    <div class="panel white">{svg(light_lockup[0], light_lockup[1], light_lockup[2], px_h=light_lockup[3])}</div>
  </div>
  <div class="row small">
    <div class="panel night header">{svg(dark_lockup[0], dark_lockup[1], dark_lockup[2], px_h=46)}<span class="nav">Attorney Directory&nbsp;&nbsp;&nbsp;For attorneys</span></div>
    <div class="panel white favs">{favs}<span class="cap">Browser tab and app icon at 16, 32 and 64 px</span></div>
  </div>
</section>'''


def build():
    out = []

    # A
    m, (w, h) = mark_section(fg=NIGHT, tile=GOLD)
    a_dark = lockup(m, w, h, True)
    m_l, _ = mark_section(fg=GOLD, tile=NIGHT)
    a_light = lockup(m_l, w, h, False)
    out.append(concept("A", "Section mark",
                       "The § sign marks a section of a statute. It says “law” at a glance and stands apart from the scales, columns and seals other legal groups use.",
                       (*a_dark, 100), (*a_light, 100), tile(*mark_section(fg=NIGHT, tile=GOLD), NIGHT, pad=0)))

    # B
    m, (w, h) = mark_c_state()
    b_dark = lockup(m, w, h, True)
    m_l, _ = mark_c_state(c_fill=INK, state_fill=GOLD)
    b_light = lockup(m_l, w, h, False)
    out.append(concept("B", "C and state",
                       "A heavy C holds the state, with the southern tail reaching into the opening. California and consumer in one letter.",
                       (*b_dark, 100), (*b_light, 100), tile(*mark_c_state(), NIGHT, pad=6)))

    # C
    wd = wordmark()
    wl = wordmark(ink=INK, rule=GOLD, sub=MUTED_L)
    out.append(concept("C", "Acronym wordmark",
                       "CCPAA set heavy and tight, with the full name under a gold rule. The most direct way to make the initials stick.",
                       (*wd, 104), (*wl, 104), tile(*mark_cc(), NIGHT, pad=16)))

    # D
    m, (w, h) = mark_state_section()
    d_dark = lockup(m, w, h, True)
    m_l, _ = mark_state_section()
    d_light = lockup(m_l, w, h, False)
    out.append(concept("D", "California and §",
                       "The state with a section sign cut out of it. California law in one shape, and a one-color mark that works as a stamp or embossing.",
                       (*d_dark, 100), (*d_light, 100), tile(*mark_state_section(), NIGHT, pad=10)))

    css = (ROOT / "site/assets/fonts").as_uri()
    html = f'''<!doctype html><html><head><meta charset="utf-8"><title>CCPAA logo concepts</title>
<style>
@font-face{{font-family:"Newsreader";src:url("{css}/newsreader.woff2") format("woff2");font-weight:200 800}}
@font-face{{font-family:"Schibsted Grotesk";src:url("{css}/schibsted-grotesk.woff2") format("woff2");font-weight:400 900}}
body{{margin:0;background:#dfe6ee;font-family:"Schibsted Grotesk",sans-serif;color:{INK};padding:48px 56px}}
h1{{font:500 34px/1.1 Newsreader,serif;margin:0 0 6px;letter-spacing:-.01em}}
.lead{{margin:0 0 36px;color:#536072;font-size:15px}}
.concept{{margin:0 0 44px}}
.concept header{{display:flex;align-items:baseline;gap:16px;margin:0 0 14px}}
.key{{font:600 15px "Schibsted Grotesk";color:#7d6030}}
h2{{font:600 26px/1 Newsreader,serif;margin:0;white-space:nowrap}}
.concept p{{margin:0;color:#536072;font-size:15px}}
.row{{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}}
.panel{{min-width:0;overflow:hidden;display:flex;align-items:center;justify-content:center;min-height:210px;padding:24px}}
.row.small .panel{{min-height:96px;justify-content:flex-start;gap:28px;padding:20px 28px}}
.night{{background:{NIGHT}}}.white{{background:{WHITE}}}
.nav{{white-space:nowrap;margin-left:auto;font:500 14px "Schibsted Grotesk";color:rgba(239,232,218,.76);letter-spacing:.02em}}
.favs svg{{flex:none}}.panel > svg{{max-width:100%;flex:none}}
.cap{{margin-left:auto;font-size:13px;color:#536072}}
</style></head><body>
<h1>CCPAA logo concepts</h1>
<p class="lead">Four directions in Newsreader Bold, the bold weight of the “Support the work” font. Each shown large on navy and white, in the site header, and as a small icon.</p>
{"".join(out)}
</body></html>'''
    dest = ROOT / "screenshots/2026-12-01-ccpaa-logo-concepts.html"
    dest.write_text(html)
    print(dest)


if __name__ == "__main__":
    build()
