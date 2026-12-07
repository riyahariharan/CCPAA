"""Renders og.jpg (social share card) and apple-touch-icon.png from the site's own assets."""
import asyncio
import sys
from pathlib import Path
from playwright.async_api import async_playwright

sys.argv = sys.argv[:1]  # build module reads its mode from argv
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "site/assets/img"
CSS = (ROOT / "site/assets/css/site.css").read_text().replace("../fonts/", "/assets/fonts/")

OG = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}
body{{margin:0;width:1200px;height:630px;overflow:hidden;background:var(--night);color:var(--ivory)}}
.og{{position:relative;display:grid;grid-template-columns:minmax(0,1fr) 520px;align-items:center;height:630px;padding:0 40px 0 84px;gap:24px;
  background:radial-gradient(60% 80% at 78% 45%,rgba(36,58,99,.65),transparent 72%)}}
.og h1{{font:300 76px/.98 var(--serif);letter-spacing:-.032em;margin:0 0 30px;color:var(--ivory)}}
.og .brand-lockup{{display:block;width:250px;height:auto;margin:0 0 46px}}
.og .engraving{{margin:0;max-width:none;width:520px}}
.og .sweep,.og .lens{{display:none}}
</style></head><body><div class="og">
<div>{build.lockup_svg("dark", cls="brand-lockup", standalone=False)}<h1>Protecting the laws that protect Californians.</h1></div>
{build.engraving()}
</div></body></html>"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        await pg.route("http://og.local/", lambda r: r.fulfill(body=OG, content_type="text/html"))
        await pg.route("http://og.local/assets/**",
                       lambda r: r.fulfill(path=str(ROOT / "site" / r.request.url.split("og.local/")[1].replace("../", ""))))
        await pg.goto("http://og.local/", wait_until="networkidle")
        await pg.evaluate("document.fonts.ready")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=str(IMG / "og.jpg"), type="jpeg", quality=90)
        pg2 = await b.new_page(viewport={"width": 180, "height": 180})
        fav = (IMG / "favicon.svg").read_text()
        fav = fav.replace('rx="104"', 'rx="0"').replace("<svg ", '<svg width="180" height="180" ', 1)
        await pg2.set_content(f'<body style="margin:0;background:#0b1322">{fav}</body>')
        await pg2.screenshot(path=str(IMG / "apple-touch-icon.png"))
        await b.close()

asyncio.run(main())
