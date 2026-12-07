"""Checks every internal link and #anchor in a build folder; lists external links."""
import re, sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

ROOT = Path(sys.argv[1]).resolve()
pages = sorted(ROOT.rglob("*.html"))
ids, links = {}, []

class P(HTMLParser):
    def __init__(s, f): super().__init__(); s.f = f; s.ids = set(); s.hrefs = []
    def handle_starttag(s, tag, a):
        a = dict(a)
        if "id" in a: s.ids.add(a["id"])
        for k in ("href", "src"):
            if k in a and tag != "link" or (tag == "link" and k == "href" and k in a):
                if a.get(k): s.hrefs.append(a[k])

for f in pages:
    p = P(f); p.feed(f.read_text()); ids[f] = p.ids; links.append((f, p.hrefs))

bad, external = [], set()
for f, hrefs in links:
    base = "file://" + str(f)
    for h in hrefs:
        if h.startswith(("mailto:", "tel:")): continue
        if h.startswith("http"):
            if not h.startswith("https://californiaconsumerprotection.org/"): external.add(h)
            continue
        if f.name == "404.html" and h.startswith("/"):
            target = ROOT / h.lstrip("/")
            frag = ""
        else:
            u = urlparse(urljoin(base, h)); target = Path(u.path); frag = u.fragment
        if target.is_dir(): target = target / "index.html"
        if not target.exists():
            bad.append((str(f.relative_to(ROOT)), h, "missing")); continue
        if frag and target.suffix == ".html" and frag not in ids.get(target, set()):
            bad.append((str(f.relative_to(ROOT)), h, "bad anchor"))
print(f"{len(pages)} pages checked; {len(bad)} broken internal links")
for b in bad: print("  BROKEN", b)
print("EXTERNAL:"); [print(" ", e) for e in sorted(external)]
