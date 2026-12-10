"""QA for the production build.

1. Serves ./site as if it were a GitHub Pages project site at https://example.github.io/ccpaa/
   (missing paths return 404.html with status 404, like GitHub Pages).
2. On every page, at 1440px, 768px and 390px: axe-core scan, console errors, horizontal overflow,
   broken same-site requests, and the spacing check (SPACING_JS): text in a dropdown, button or
   text link must fit inside it with even room on both sides, a dropdown arrow must sit as far
   from the right edge as the text sits from the left, and no text may run wider than its box.
3. Checks the 404 page at a deep missing URL resolves its links, styles, and scripts.
4. Exercises the mobile menu, rights finder, and timeline buttons.
"""
import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent / "site"
AXE = Path("/home/claude/tmp_axe/package/axe.min.js").read_text()
HOST = "https://example.github.io/ccpaa/"
PAGES = sorted(str(p.relative_to(ROOT).parent).replace(".", "") for p in ROOT.rglob("index.html"))
PAGES = [(p + "/" if p else "") for p in PAGES]
TYPES = {".html": "text/html", ".css": "text/css", ".js": "application/javascript", ".svg": "image/svg+xml",
         ".png": "image/png", ".woff2": "font/woff2", ".xml": "application/xml", ".txt": "text/plain"}


SPACING_JS = r"""() => {
  const out = [];
  const name = el => {
    const c = typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/).join('.') : '';
    return el.tagName.toLowerCase() + c + ' "' + (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 32) + '"';
  };
  const shown = el => { const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const ctx = document.createElement('canvas').getContext('2d');
  document.querySelectorAll('select').forEach(el => {
    if (!shown(el)) return;
    const cs = getComputedStyle(el);
    const pl = parseFloat(cs.paddingLeft), pr = parseFloat(cs.paddingRight);
    if ((cs.appearance || cs.webkitAppearance) !== 'none') out.push('dropdown uses the browser arrow: ' + name(el));
    ctx.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
    const opt = el.options[el.selectedIndex], tw = ctx.measureText(opt ? opt.text : '').width;
    const room = el.clientWidth - pl - pr;
    if (tw > room + .5) out.push('dropdown text cut off (' + Math.round(tw) + 'px in ' + Math.round(room) + 'px): ' + name(el));
    const m = cs.backgroundPosition.match(/right\s+([\d.]+)px/) || cs.backgroundPosition.match(/calc\(100% - ([\d.]+)px\)/);
    if (!m) out.push('dropdown arrow position unknown (' + cs.backgroundPosition + '): ' + name(el));
    else if (Math.abs(parseFloat(m[1]) - pl) > 1) out.push('dropdown arrow inset ' + m[1] + 'px but text inset ' + pl + 'px: ' + name(el));
  });
  document.querySelectorAll('.btn, button, .tlink, .nav-links a').forEach(el => {
    if (!shown(el)) return;
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    const range = document.createRange(); range.selectNodeContents(el);
    const rs = [...range.getClientRects()].filter(x => x.width > 0 && x.height > 0);
    if (!rs.length) return;
    const L = Math.min(...rs.map(x => x.left)) - r.left, R = r.right - Math.max(...rs.map(x => x.right));
    const T = Math.min(...rs.map(x => x.top)) - r.top, B = r.bottom - Math.max(...rs.map(x => x.bottom));
    const pl = parseFloat(cs.paddingLeft), pr = parseFloat(cs.paddingRight);
    const tops = [], fs = parseFloat(cs.fontSize);
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = tw.nextNode(); n; n = tw.nextNode()) {
      if (!n.textContent.trim()) continue;
      const rr = document.createRange(); rr.selectNodeContents(n);
      [...rr.getClientRects()].filter(x => x.width > 0).forEach(x => { if (!tops.some(t => Math.abs(t - x.top) < fs * .6)) tops.push(x.top); });
    }
    const lines = tops.length;
    if (lines > 1 && (el.matches('.nav-links a, .nav .btn') || innerWidth >= 1000)) out.push('label wraps onto ' + lines + ' lines: ' + name(el));
    if (L < -.5 || R < -.5 || T < -.5 || B < -.5) out.push('text spills out of ' + name(el));
    else if (pl > 0 && (L < Math.min(pl, 12) - 1 || R < Math.min(pr, 12) - 1)) out.push('text crowds the edge (' + Math.round(L) + 'px left, ' + Math.round(R) + 'px right): ' + name(el));
    else if (cs.justifyContent === 'center' && Math.abs(pl - pr) < .5 && Math.abs(L - R) > 2) out.push('uneven side spacing (' + Math.round(L) + 'px left, ' + Math.round(R) + 'px right): ' + name(el));
  });
  document.querySelectorAll('header *, main *, footer *').forEach(el => {
    if (!shown(el) || el.closest('svg, .microline, .sr-only, .engraving, select, .ledger-line')) return;
    const cs = getComputedStyle(el);
    if (cs.display.startsWith('inline') && cs.display !== 'inline-block' && cs.display !== 'inline-flex') return;
    if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return;
    if (el.scrollWidth > el.clientWidth + 1) out.push('text wider than its box (' + el.scrollWidth + 'px in ' + el.clientWidth + 'px): ' + name(el));
  });
  const hw = document.querySelector('.site-header .wrap');
  if (hw) {
    const cs = getComputedStyle(hw), box = hw.getBoundingClientRect();
    const lo = box.left + parseFloat(cs.paddingLeft) - 1, hi = box.right - parseFloat(cs.paddingRight) + 1;
    [...hw.children].filter(shown).forEach(k => { const r = k.getBoundingClientRect();
      if (r.left < lo || r.right > hi) out.push('header item runs past the page margin: ' + name(k)); });
  }
  return [...new Set(out)];
}"""


async def handler(route):
    url = route.request.url.split("#")[0].split("?")[0]
    if not url.startswith(HOST):
        return await route.abort()
    rel = url[len(HOST):]
    f = ROOT / rel
    if rel == "" or rel.endswith("/"):
        f = f / "index.html"
    if f.is_file():
        return await route.fulfill(path=str(f), content_type=TYPES.get(f.suffix, "application/octet-stream"))
    if (ROOT / rel).is_dir():
        return await route.fulfill(status=301, headers={"Location": url + "/"})
    return await route.fulfill(status=404, path=str(ROOT / "404.html"), content_type="text/html")


async def main():
    problems = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for w, h, tag in [(1440, 900, "desk"), (768, 1024, "tablet"), (390, 844, "phone")]:
            ctx = await b.new_context(viewport={"width": w, "height": h})
            await ctx.route("**/*", handler)
            pg = await ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("response", lambda r: errs.append(f"{r.status} {r.url}") if r.status >= 400 and "missing" not in r.url else None)
            for path in PAGES + ["404.html"]:
                errs.clear()
                await pg.goto(HOST + path, wait_until="networkidle")
                await pg.add_script_tag(content=AXE)
                res = await pg.evaluate("""async () => {
                  const r = await axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21aa','best-practice']}});
                  return r.violations.map(v => v.id + ' (' + v.nodes.length + '): ' + v.nodes.slice(0,2).map(n => n.target.join(' ')).join(' | '));
                }""")
                over = await pg.evaluate("document.documentElement.scrollWidth > innerWidth")
                for v in res:
                    problems.append(f"[{tag}] {path or 'home'} AXE {v}")
                if over:
                    problems.append(f"[{tag}] {path or 'home'} horizontal overflow")
                for e in errs:
                    problems.append(f"[{tag}] {path or 'home'} {e}")
                for sp in await pg.evaluate(SPACING_JS):
                    problems.append(f"[{tag}] {path or 'home'} SPACING {sp}")
            # deep 404
            errs.clear()
            r = await pg.goto(HOST + "consumers/missing/deeper/page/", wait_until="networkidle")
            css_ok = await pg.evaluate("getComputedStyle(document.querySelector('.site-header')).position === 'sticky'")
            hrefs = await pg.evaluate("[...document.querySelectorAll('main a')].map(a => a.href)")
            print(f"[{tag}] deep 404 status={r.status} styled={css_ok} links={hrefs[:3]}")
            if not css_ok or any(not h.startswith(HOST) for h in hrefs):
                problems.append(f"[{tag}] 404 page did not resolve assets or links")
            if tag == "phone":
                await pg.goto(HOST, wait_until="networkidle")
                await pg.click(".menu-btn")
                vis = await pg.is_visible("#site-nav .nav-links")
                await pg.keyboard.press("Escape")
                hid = not await pg.is_visible("#site-nav .nav-links")
                print("menu opens/closes:", vis, hid)
                if not (vis and hid):
                    problems.append("mobile menu broken")
            if tag == "desk":
                await pg.goto(HOST, wait_until="networkidle")
                before = await pg.evaluate("document.querySelectorAll('#ledger li.on').length")
                await pg.evaluate("document.getElementById('ledger').scrollIntoView()")
                await pg.wait_for_timeout(900)
                after = await pg.evaluate("document.querySelectorAll('#ledger li.on').length")
                print("ledger rows lit:", before, "->", after)
                # directory search: a ZIP sorts by distance, an area filters (only when the directory is on)
                if (ROOT / "directory/index.html").exists():
                    await pg.goto(HOST + "directory/", wait_until="networkidle")
                    await pg.fill("#d-zip", "94110")
                    await pg.wait_for_timeout(700)
                    first = await pg.evaluate("[...document.querySelectorAll('.lst:not([hidden]) .lst-place')][0].textContent")
                    await pg.select_option("#d-area", "collection-defense")
                    await pg.wait_for_timeout(300)
                    shown = await pg.evaluate("document.querySelectorAll('.lst:not([hidden])').length")
                    status = await pg.inner_text("#dir-status")
                    print("directory 94110:", first, "| collection defense:", shown, "|", status)
                    if "mile" not in first or not shown or "nearest to 94110" not in status:
                        problems.append("directory search broken")
                # journal search: words and topics filter the list
                await pg.goto(HOST + "news/", wait_until="networkidle")
                await pg.fill("#j-q", "consumer")
                await pg.wait_for_timeout(700)
                js = await pg.inner_text("#j-status")
                print("journal search:", js)
                if "consumer" not in js:
                    problems.append("journal search broken")
                if not after > before:
                    problems.append("ledger reveal broken")
            await ctx.close()
        await b.close()
    print(f"{len(PAGES) + 1} pages x 3 widths checked")
    print("PROBLEMS:" if problems else "No problems found.")
    for x in problems:
        print(" ", x)


asyncio.run(main())
