"""Renders three logo directions for the CCPAA onto one comparison sheet."""
import asyncio, json, math
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
CA = json.loads((ROOT / "src/california.json").read_text())
DEPS = Path("/home/claude/ccpaa_deps")
FONTS = {
    "/f/schibsted.woff2": DEPS / "fontsource-variable-schibsted-grotesk-5.3.0/package/files/schibsted-grotesk-latin-wght-normal.woff2",
    "/f/newsreader.woff2": DEPS / "fontsource-variable-newsreader-5.3.0/package/files/newsreader-latin-opsz-normal.woff2",
}


def star(cx, cy, r, inner=0.42, points=5, rot=-90):
    pts = []
    for i in range(points * 2):
        rr = r if i % 2 == 0 else r * inner
        a = math.radians(rot + i * 180 / points)
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return "M" + "L".join(pts) + "Z"


SAC = CA["sacramento"]

# A: capital star
def mark_a(field="#0e3a46", accent="#e4572e"):
    return (f'<svg viewBox="0 0 400 460"><path fill="{field}" d="{CA["mainland"]}"/>'
            f'<circle cx="{SAC[0]}" cy="{SAC[1]}" r="30" fill="#fff"/>'
            f'<path fill="{accent}" d="{star(SAC[0], SAC[1], 25)}"/></svg>')


# B: poppy of four petals (educate, advocate, litigate, ethics)
def mark_b(petal="#e4572e", petal2="#e4572e", center="#1e3b2f", seam="#fff"):
    petals = []
    for (dx, dy) in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        petals.append(f'<circle cx="{100 + dx * 29}" cy="{100 + dy * 29}" r="43" fill="{petal}" stroke="{seam}" stroke-width="6" paint-order="stroke"/>')
    rays = "".join(f'<line x1="100" y1="100" x2="{100 + 27 * math.cos(math.radians(a)):.1f}" y2="{100 + 27 * math.sin(math.radians(a)):.1f}" stroke="{center}" stroke-width="2.2" stroke-linecap="round"/>'
                   for a in range(0, 360, 30))
    return (f'<svg viewBox="0 0 200 200">{"".join(petals)}{rays}'
            f'<circle cx="100" cy="100" r="14" fill="{center}"/></svg>')


# C: seal
def mark_c(field="#10304a", gold="#c99a2e"):
    ca = f'<g transform="translate(59 47) scale(.205)"><path fill="{field}" d="{CA["mainland"]}"/><path fill="{gold}" d="{star(SAC[0], SAC[1], 34)}"/></g>'
    return f"""<svg viewBox="0 0 200 200">
<defs><path id="top" d="M 25 100 A 75 75 0 0 1 175 100"/><path id="bot" d="M 17 100 A 83 83 0 0 0 183 100"/></defs>
<circle cx="100" cy="100" r="97" fill="{field}"/><circle cx="100" cy="100" r="91" fill="none" stroke="{gold}" stroke-width="1.6"/>
<circle cx="100" cy="100" r="62" fill="#fff"/><circle cx="100" cy="100" r="58" fill="none" stroke="{gold}" stroke-width="1.2"/>
<text font-family="Schibsted Grotesk" font-weight="750" font-size="12" letter-spacing=".9" fill="#fff"><textPath href="#top" startOffset="50%" text-anchor="middle">CALIFORNIA CONSUMER PROTECTION</textPath></text>
<text font-family="Schibsted Grotesk" font-weight="750" font-size="12" letter-spacing="1.4" fill="#fff"><textPath href="#bot" startOffset="50%" text-anchor="middle" dominant-baseline="hanging">ATTORNEYS ASSOCIATION</textPath></text>
<path fill="{gold}" d="{star(21, 100, 4.5)}"/><path fill="{gold}" d="{star(179, 100, 4.5)}"/>
{ca}</svg>"""


def lockup(mark, line1, line2, font, w1, w2, color="#12211f", muted="#4c5a58", mark_w=72, size=21):
    return f"""<div class="lockup" style="color:{color}">
<div style="width:{mark_w}px;flex:none">{mark}</div>
<div style="white-space:nowrap"><div style="font:{w1} {size}px/1.08 '{font}';letter-spacing:-.012em">{line1}</div>
<div style="font:{w2} {size}px/1.08 '{font}';letter-spacing:-.005em;color:{muted}">{line2}</div></div></div>"""


OPTIONS = [
    ("A. Capital star",
     "California with a star on Sacramento, the capital, where the association lobbies. Modern, civic, statewide.",
     lockup(mark_a(), "California Consumer Protection", "Attorneys Association", "Schibsted Grotesk", 800, 500, mark_w=58),
     lockup(mark_a("#ffffff", "#e4572e").replace('fill="#fff"/>', 'fill="#0e3a46"/>'), "California Consumer Protection", "Attorneys Association", "Schibsted Grotesk", 800, 500, color="#fff", muted="#b9d0d2", mark_w=58),
     ["#0e3a46", "#e4572e", "#eef3f2", "#12211f"], "Schibsted Grotesk + Newsreader", "#0e3a46",
     mark_a()),
    ("B. Poppy",
     "California's state flower drawn as four petals, one for each commitment: educate, advocate, litigate, and ethics. Warm and approachable.",
     lockup(mark_b(), "California Consumer Protection", "Attorneys Association", "Newsreader", 650, 400, mark_w=56, size=22),
     lockup(mark_b(seam="#1e3b2f", center="#0f2a20"), "California Consumer Protection", "Attorneys Association", "Newsreader", 650, 400, color="#fff", muted="#c4d6cc", mark_w=56, size=22),
     ["#1e3b2f", "#e4572e", "#eef2ee", "#14201a"], "Newsreader + Schibsted Grotesk", "#1e3b2f",
     mark_b()),
    ("C. Seal",
     "A circular seal with the full name and California at its center. Traditional and institutional, like a bar association.",
     lockup(mark_c(), "California Consumer Protection", "Attorneys Association", "Newsreader", 650, 400, mark_w=70, size=22),
     lockup(mark_c(), "California Consumer Protection", "Attorneys Association", "Newsreader", 650, 400, color="#fff", muted="#c9d3dd", mark_w=70, size=22),
     ["#10304a", "#c99a2e", "#f1f3f6", "#121a24"], "Newsreader + Schibsted Grotesk", "#10304a",
     mark_c()),
]


def sheet():
    cols = []
    for name, desc, light, dark, palette, type_, field, icon in OPTIONS:
        sw = "".join(f'<span style="background:{c}"></span>' for c in palette)
        cols.append(f"""<section>
<h2>{name}</h2><p class="d">{desc}</p>
<div class="tile light">{light}</div>
<div class="tile" style="background:{field}">{dark}</div>
<div class="row"><div class="icon">{icon}</div><div class="icon sm">{icon}</div><div class="sw">{sw}</div></div>
<p class="t">Type: {type_}</p></section>""")
    return f"""<!DOCTYPE html><html><head><style>
@font-face{{font-family:"Schibsted Grotesk";src:url(/f/schibsted.woff2);font-weight:400 900}}
@font-face{{font-family:"Newsreader";src:url(/f/newsreader.woff2);font-weight:200 800}}
body{{margin:0;padding:40px;background:#e9ebee;font-family:"Schibsted Grotesk";color:#12211f;width:1680px;box-sizing:border-box}}
main{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px}}
section{{background:#fff;border-radius:14px;padding:28px}}
h2{{margin:0 0 6px;font-size:26px}} .d{{margin:0 0 20px;font:400 17px/1.45 Newsreader;color:#3d4a48;min-height:75px}}
.tile{{border-radius:10px;padding:30px 24px;margin-bottom:14px;border:1px solid #e3e6e9}} .tile.light{{background:#fff}}
.lockup{{display:flex;align-items:center;gap:16px}}
.row{{display:flex;align-items:center;gap:18px;margin-top:6px}}
.icon{{width:84px;height:84px;border:1px solid #e3e6e9;border-radius:16px;display:grid;place-items:center;padding:12px;box-sizing:border-box}}
.icon.sm{{width:40px;height:40px;padding:5px;border-radius:9px}}
.icon svg{{width:100%;height:100%}}
.sw{{display:flex;margin-left:auto}} .sw span{{width:34px;height:34px;border-radius:50%;margin-left:-6px;border:3px solid #fff}}
.t{{font-size:14px;color:#5b6664;margin:16px 0 0}}
</style></head><body><main>{''.join(cols)}</main></body></html>"""


async def main():
    html = sheet()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": 1680, "height": 700}, device_scale_factor=1)
        await pg.route("http://logo.local/", lambda r: r.fulfill(body=html, content_type="text/html"))
        def font_route(path):
            async def h(route):
                await route.fulfill(path=str(path), content_type="font/woff2")
            return h
        for k, v in FONTS.items():
            await pg.route(f"http://logo.local{k}", font_route(v))
        await pg.goto("http://logo.local/", wait_until="networkidle")
        await pg.wait_for_timeout(400)
        out = ROOT / "screenshots"
        out.mkdir(exist_ok=True)
        await pg.screenshot(path=str(out / "2026-11-27-ccpaa-logo-options.png"), full_page=True)
        await b.close()

asyncio.run(main())
