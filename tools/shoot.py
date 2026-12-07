"""Screenshot pages of the local build. Usage: shoot.py <out_dir> <page> [<page> ...]
Serves ./site over http so folder URLs resolve like production."""
import asyncio
import sys
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent / "site"
OUT = Path(sys.argv[1])
PAGES = sys.argv[2:] or [""]
WIDTHS = [(1440, 900, "desk"), (390, 844, "phone")]


def serve():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    handler.log_message = lambda *a, **k: None
    srv = ThreadingHTTPServer(("127.0.0.1", 8771), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv = serve()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for w, h, tag in WIDTHS:
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg = await ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            for path in PAGES:
                await pg.goto(f"http://127.0.0.1:8771/{path}", wait_until="networkidle")
                await pg.wait_for_timeout(4200)
                name = (path.strip("/").replace("/", "_") or "home") + f"-{tag}"
                await pg.screenshot(path=str(OUT / f"{name}-top.png"))
                await pg.screenshot(path=str(OUT / f"{name}-full.png"), full_page=True)
                over = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                if over:
                    errors.append(f"{path} {tag}: horizontal overflow")
            if errors:
                print(tag, "ERRORS:", errors)
            await ctx.close()
        await b.close()
    srv.shutdown()


asyncio.run(main())
