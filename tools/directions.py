"""Renders three premium hero directions for review. Output: screenshots/2026-11-27-ccpaa-directions.png"""
import asyncio
import json
import math
import random
import re
import sys
from pathlib import Path

from playwright.async_api import async_playwright
from shapely.geometry import Polygon, MultiPolygon

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from brand import CA, SAC, star  # noqa: E402

FONTS = ROOT / "site/assets/fonts"
CASLON = Path("/home/claude/ccpaa_deps/node_modules/@fontsource/libre-caslon-display/files/libre-caslon-display-latin-400-normal.woff2")
OUT = ROOT / "screenshots/directions"
OUT.mkdir(parents=True, exist_ok=True)

LAWS = ["Song-Beverly Consumer Warranty Act", "Consumers Legal Remedies Act", "Unfair Competition Law",
        "False Advertising Law", "Rosenthal Fair Debt Collection Practices Act", "Tanner Consumer Protection Act",
        "Automobile Sales Finance Act", "CARS Act", "Honest Pricing Law", "Automatic Renewal Law",
        "Consumer Credit Reporting Agencies Act", "Consumer Financial Protection Law",
        "Fair Debt Buying Practices Act", "Debt Collection Licensing Act"]

pts = [tuple(map(float, p)) for p in re.findall(r"(-?[\d.]+),(-?[\d.]+)", CA["mainland"])]
STATE = Polygon(pts).buffer(0)


def ring_paths(step=6.2, first=3.2):
    out, d = [], first
    while True:
        g = STATE.buffer(-d, join_style=1).simplify(0.6)
        if g.is_empty:
            break
        polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
        for p in polys:
            if p.area < 120:
                continue
            c = list(p.exterior.coords)
            out.append(("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in c) + "Z", p.exterior.length))
        d += step
    return out


def contour_art(color, star_ring):
    rings = ring_paths()
    rng = random.Random(7)
    defs, texts = [], []
    for i, (d, length) in enumerate(rings):
        names = LAWS[:]
        rng.shuffle(names)
        seq = " • ".join(names) + " • "
        reps = int(length / (len(seq) * 2.6)) + 2
        defs.append(f'<path id="r{i}" d="{d}"/>')
        texts.append(f'<text class="mt"><textPath href="#r{i}" startOffset="{-rng.random()*200:.0f}">{seq * reps}</textPath></text>')
    sx, sy = SAC
    return f"""<svg class="art" viewBox="-10 -6 420 472" aria-hidden="true">
<defs>{''.join(defs)}<clipPath id="cl"><path d="{CA['mainland']}"/></clipPath></defs>
<g clip-path="url(#cl)" fill="{color}">{''.join(texts)}</g>
<path d="{CA['full']}" fill="none" stroke="{color}" stroke-width=".7" opacity=".9"/>
<circle cx="{sx}" cy="{sy}" r="11" fill="var(--bg)"/>
<circle cx="{sx}" cy="{sy}" r="11" fill="none" stroke="{star_ring}" stroke-width=".6"/>
<path fill="#e4572e" d="{star(sx, sy, 8)}"/>
</svg>"""


def lines_art(color):
    rng = random.Random(1970)
    lines, y, i = [], 7.0, 0
    while y < 462:
        names = LAWS[:]
        rng.shuffle(names)
        seq = " ".join(names)
        lines.append(f'<text x="{-rng.random()*300:.0f}" y="{y:.1f}">{seq} {seq}</text>')
        y += 8.4
        i += 1
    sx, sy = SAC
    return f"""<svg class="art" viewBox="-10 -6 420 472" aria-hidden="true">
<defs><clipPath id="cl"><path d="{CA['full']}"/></clipPath></defs>
<g clip-path="url(#cl)" class="mt" fill="{color}">{''.join(lines)}</g>
<path d="{CA['full']}" fill="none" stroke="{color}" stroke-width=".6"/>
<circle cx="{sx}" cy="{sy}" r="10" fill="var(--bg)"/>
<path fill="#e4572e" d="{star(sx, sy, 8)}"/>
</svg>"""


def rosette(cx, cy, R, color, n=48, k=11, amp=0.16, w=0.45):
    """Guilloche rosette: n phase-shifted closed curves."""
    paths = []
    for j in range(n):
        ph = 2 * math.pi * j / n
        p = []
        for s in range(0, 721):
            t = 2 * math.pi * s / 720
            r = R * (1 - amp + amp * math.cos(k * t + ph)) * (1 - 0.06 * math.cos(3 * t - ph * 2))
            p.append(f"{cx + r*math.cos(t):.2f},{cy + r*math.sin(t):.2f}")
        paths.append("M" + "L".join(p) + "Z")
    return f'<g fill="none" stroke="{color}" stroke-width="{w}">' + "".join(f'<path d="{d}"/>' for d in paths) + "</g>"


def band(width, color, h=36, n=9):
    paths = []
    for j in range(n):
        ph = j * math.pi / n
        p = [f"{x:.1f},{h/2 + (h/2-2)*math.sin(x/38 + ph)*math.cos(x/97 - ph):.2f}" for x in range(0, width + 1, 4)]
        paths.append("M" + "L".join(p))
    return f'<svg class="band" viewBox="0 0 {width} {h}" preserveAspectRatio="none" aria-hidden="true"><g fill="none" stroke="{color}" stroke-width=".6">' + "".join(f'<path d="{d}"/>' for d in paths) + "</g></svg>"


FONT_CSS = f"""
@font-face{{font-family:N;src:url({FONTS/'newsreader.woff2'});font-weight:200 800}}
@font-face{{font-family:S;src:url({FONTS/'schibsted-grotesk.woff2'});font-weight:400 900}}
@font-face{{font-family:C;src:url({CASLON})}}
*{{box-sizing:border-box}} body{{margin:0;width:1440px;height:900px;overflow:hidden;background:var(--bg);color:var(--fg)}}
a{{color:inherit;text-decoration:none}}
header{{display:flex;align-items:center;gap:40px;padding:30px 84px;position:relative;z-index:2}}
.lock{{display:flex;align-items:center;gap:14px}} .lock svg{{height:40px}}
.lock b{{display:block;font:500 17px/1.15 N;letter-spacing:.005em}} .lock span{{font:400 15px/1.15 N;opacity:.7}}
nav{{margin-left:auto;display:flex;gap:34px;font:450 14.5px S;letter-spacing:.01em;opacity:.86}}
.cta{{font:550 14px S;letter-spacing:.02em;padding:13px 20px;border:1px solid var(--acc);color:var(--acc);border-radius:2px}}
.hero{{display:grid;grid-template-columns:1fr 600px;gap:40px;padding:36px 84px 0;align-items:center;height:760px;position:relative}}
h1{{margin:0 0 30px;font-weight:300;font-family:N;font-size:96px;line-height:.98;letter-spacing:-.028em;font-variation-settings:'opsz' 72}}
.lede{{font:400 21px/1.55 N;max-width:34em;opacity:.78;margin:0 0 40px}}
.btns{{display:flex;gap:28px;align-items:center;font:550 15px S;letter-spacing:.015em}}
.solid{{background:var(--fg);color:var(--bg);padding:17px 26px;border-radius:2px}}
.line{{border-bottom:1px solid currentColor;padding-bottom:4px}}
.art{{height:700px;width:auto;display:block}}
.mt{{font:500 5.1px S;letter-spacing:.02em}}
.band{{position:absolute;left:0;right:0;bottom:0;width:100%;height:36px}}
.note{{position:absolute;left:84px;bottom:58px;font:400 13px S;letter-spacing:.02em;opacity:.6}}
"""


def page(css, header_mark, art, h1, extra=""):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{FONT_CSS}{css}</style></head><body>
<header><div class="lock">{header_mark}<div><b>California Consumer Protection</b><span>Attorneys Association</span></div></div>
<nav><a>Know your rights</a><a>Attorneys</a><a>Advocacy</a><a>Journal</a><a>About</a></nav><a class="cta">Founding membership</a></header>
<section class="hero"><div>{h1}
<p class="lede">An association of California consumer attorneys and advocates, formed to defend the rights the state's consumer laws guarantee.</p>
<div class="btns"><a class="solid">Know your rights</a><a class="line">For attorneys</a></div></div>
<div>{art}</div>{extra}</section></body></html>"""


def mark(field, accent="#e4572e"):
    sx, sy = SAC
    return (f'<svg viewBox="0 0 400 460"><path fill="{field}" d="{CA["mainland"]}"/>'
            f'<circle cx="{sx}" cy="{sy}" r="30" fill="var(--bg)"/><path fill="{accent}" d="{star(sx, sy, 24)}"/></svg>')


A = page("""
:root{--bg:#0b1322;--fg:#efe8da;--acc:#c9a86c}
body{background:radial-gradient(120% 90% at 78% 40%,#13203a 0%,#0b1322 60%)}
.rose{position:absolute;right:-40px;top:20px;width:820px;height:820px;opacity:.16;pointer-events:none}
""", mark("#efe8da"), contour_art("#c9a86c", "#c9a86c"),
    "<h1>Protecting the laws that protect Californians.</h1>",
    f'<svg class="rose" viewBox="0 0 800 800" aria-hidden="true">{rosette(400, 400, 380, "#c9a86c", n=60, k=13)}</svg>{band(1440, "rgba(201,168,108,.35)")}')

B = page("""
:root{--bg:#fafaf8;--fg:#111417;--acc:#111417}
.mt{fill:rgba(17,20,23,.42)}
h1{font-size:104px}
""", mark("#111417"), lines_art("rgba(17,20,23,.38)"),
    "<h1>Protecting the laws that protect Californians.</h1>")

C = page("""
:root{--bg:#0f2822;--fg:#f1ead9;--acc:#b8955a}
h1{font-family:C;font-weight:400;font-size:88px;line-height:1.02;letter-spacing:-.012em}
.seal{width:600px;height:600px;display:block}
""", mark("#f1ead9"),
    f"""<svg class="seal" viewBox="0 0 600 600" aria-hidden="true">{rosette(300, 300, 290, "rgba(184,149,90,.75)", n=54, k=17, amp=.12, w=.5)}
{rosette(300, 300, 214, "rgba(184,149,90,.5)", n=40, k=9, amp=.2, w=.5)}
<circle cx="300" cy="300" r="150" fill="#0f2822" stroke="#b8955a" stroke-width="1"/>
<g transform="translate(222 212) scale(.39)"><path fill="#f1ead9" d="{CA['mainland']}"/><circle cx="{SAC[0]}" cy="{SAC[1]}" r="30" fill="#0f2822"/><path fill="#e4572e" d="{star(SAC[0], SAC[1], 24)}"/></g>
<defs><path id="sr" d="M300,300 m-128,0 a128,128 0 1,1 256,0 a128,128 0 1,1 -256,0"/></defs>
<text font-family="N" font-size="13.5" letter-spacing="2.4" fill="#b8955a"><textPath href="#sr">California Consumer Protection Attorneys Association • Founded by Daniel T. LeBel • </textPath></text></svg>""",
    "<h1>Protecting the laws that protect Californians.</h1>",
    band(1440, "rgba(184,149,90,.4)"))


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": 1440, "height": 900})
        for name, html in (("a", A), ("b", B), ("c", C)):
            f = OUT / f"{name}.html"
            f.write_text(html)
            await pg.goto(f.as_uri())
            await pg.evaluate("document.fonts.ready")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=str(OUT / f"{name}.png"))
        await b.close()


asyncio.run(main())
