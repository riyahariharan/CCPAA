"""Static site generator for the California Consumer Protection Attorneys Association (version 2).

Usage:
  python3 src/build.py            production build in ./site (folder URLs; works on GitHub Pages)
  python3 src/build.py preview    local preview in ./local-preview (links end in index.html)
  python3 src/build.py artifact   labeled concept build in ./artifact-preview (contact actions off)
"""
import datetime
import html
import json
import random
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brand import CA, CITIES, LAWS, lockup_svg, star, wordmark_svg  # noqa: E402
from content import HELP, DIRECTORY, TIMELINE, POSTS  # noqa: E402
from directory import AREAS, ATTORNEYS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ARGS = sys.argv[1:]
MODE = "artifact" if "artifact" in ARGS else ("preview" if "preview" in ARGS else "prod")
OUT = ROOT / {"prod": "site", "preview": "local-preview", "artifact": "artifact-preview"}[MODE]

# ---- placeholders (see handoff notes) ----
BASE = "https://californiaconsumerprotection.org/"
# The address is never written into the HTML. Where it is shown, it reads "info [at] domain [dot] com".
# Email buttons get it from data-m (base64 of the reversed address), which site.js decodes on click,
# so robots that read page source find nothing to collect. Set EMAIL_DOMAIN once the domain is chosen.
EMAIL_USER = "info"
EMAIL_DOMAIN = "domain.com"
ORG = "California Consumer Protection Attorneys Association"
YEAR = "2026"
UPDATED = "November 2026"

# The Attorney Directory is turned off for launch. Its page, listings (src/directory.py), ZIP table
# (src/data/ca-zips.js), styles and scripts all stay in the repo. Set this to True and rebuild to bring
# back the page and every link to it.
DIRECTORY_ON = False

NAV = ([("directory/", "Attorney Directory")] if DIRECTORY_ON else []) + [
       ("attorneys/", "For Attorneys"), ("advocacy/", "Advocacy"), ("news/", "Journal"), ("about/", "About")]


def _mail_data():
    import base64
    return base64.b64encode(f"{EMAIL_USER}@{EMAIL_DOMAIN}"[::-1].encode()).decode()


def mail(label, subject, cur, cls="", absolute=False):
    """An email link that robots can't read. label=None shows the address spelled out, as in
    "info [at] domain [dot] com". Without JavaScript the link goes to the Contact section."""
    c = f' class="{cls}"' if cls else ""
    s_attr = f' data-s="{subject}"' if subject else ""
    shown = label if label is not None else spelled_email()
    return (f'<a{c} href="{href("get-involved/#contact", cur, absolute)}" data-m="{_mail_data()}"{s_attr}>'
            f'{shown}</a>')


def mail_to(label, m, subject, cur, cls=""):
    """Like mail(), for an address stored already encoded (directory listings)."""
    c = f' class="{cls}"' if cls else ""
    s_attr = f' data-s="{subject}"' if subject else ""
    return f'<a{c} href="{href("get-involved/#contact", cur)}" data-m="{m}"{s_attr}>{label}</a>'


def spelled_email():
    return f'{EMAIL_USER} [at] {EMAIL_DOMAIN.replace(".", " [dot] ")}'


# ------------------------------------------------------------------ helpers

def href(target, cur, absolute=False):
    if target.startswith(("http", "mailto:", "tel:", "#")):
        return target
    if absolute:
        return "/" + target
    prefix = "../" * cur.count("/")
    path, _, frag = target.partition("#")
    if MODE in ("preview", "artifact") and (path == "" or path.endswith("/")):
        path = path + "index.html"
    out = (prefix + path) or "./"
    return out + ("#" + frag if frag else "")


ICONS = {
    "menu": '<path d="M4 8h16M4 16h16"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
}


def icon(name):
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" '
            f'stroke-linecap="round" aria-hidden="true">{ICONS[name]}</svg>')


def diamond(fill):
    return f'<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M6 1l5 5-5 5-5-5z" fill="{fill}" stroke="{fill}"/></svg>'


def microline(cls=""):
    rng = random.Random(len(cls) + 3)
    names = LAWS[:]
    rng.shuffle(names)
    text = " • ".join(names * 3)
    return f'<div class="microline {cls}" data-text="{text}" aria-hidden="true"></div>'


def brand(cur, absolute=False, stacked=False):
    """Header: CCPAA with its gold rule, the full name beside it (hidden on phones).
    Footer (stacked): the full logo with the name under the rule."""
    if stacked:
        logo = lockup_svg("dark", cls="brand-lockup", standalone=False).replace(f'role="img" aria-label="{ORG}"', 'aria-hidden="true"')
        return f'<a class="brand brand-stacked" href="{href("", cur, absolute)}" aria-label="{ORG}, home">{logo}</a>'
    return (f'<a class="brand" href="{href("", cur, absolute)}" aria-label="{ORG}, home">{wordmark_svg(cls="brand-mark")}'
            '<span class="brand-text" aria-hidden="true">California Consumer Protection<span>Attorneys Association</span></span></a>')


def header(cur, absolute):
    links = []
    for t, label in NAV:
        active = cur == t or (t != "" and cur.startswith(t))
        aria = ' aria-current="page"' if active else ""
        links.append(f'<li><a href="{href(t, cur, absolute)}"{aria}>{label}</a></li>')
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    {brand(cur, absolute)}
    <button class="menu-btn" type="button" aria-label="Menu" aria-expanded="false" aria-controls="site-nav"><span class="i-open">{icon("menu")}</span><span class="i-close">{icon("close")}</span><span class="menu-label">Menu</span></button>
    <nav class="nav" id="site-nav" aria-label="Main">
      <ul class="nav-links">{''.join(links)}</ul>
      <a class="btn btn-outline" href="{href('get-involved/#membership', cur, absolute)}">Founding Membership</a>
    </nav>
  </div>
</header>"""


def footer(cur, absolute):
    a = lambda t: href(t, cur, absolute)
    find_help = (f"""<div><h2>Find help</h2><ul><li><a href="{a('directory/')}">Attorney Directory</a></li><li><a href="{a('directory/#help')}">Lawyer referral services</a></li></ul></div>"""
                 if DIRECTORY_ON else "")
    return f"""<footer class="site-footer">
  {microline()}
  <div class="wrap foot-grid{'' if DIRECTORY_ON else ' foot-3'}">
    <div class="foot-brand">
      {brand(cur, absolute, stacked=True)}
      <p>An association of consumer attorneys and advocates defending the laws that protect Californians.</p>
    </div>
    {find_help}
    <div><h2>The association</h2><ul>
      <li><a href="{a('about/')}">About</a></li><li><a href="{a('attorneys/')}">For Attorneys</a></li>
      <li><a href="{a('advocacy/')}">Advocacy</a></li><li><a href="{a('news/')}">Journal</a></li>
      <li><a href="{a('get-involved/')}">Get involved</a></li></ul></div>
    <div><h2>Contact</h2><ul>
      <li>{mail(None, "", cur, "email", absolute)}</li>
      <li>Serving consumers and attorneys across California</li></ul></div>
  </div>
  <div class="wrap foot-legal">
    <p>The {ORG} provides general information about consumer protection law. It is not legal advice, and reading this site or contacting the association does not create an attorney-client relationship. If you need legal help, contact a lawyer or a certified lawyer referral service.</p>
    <p>&copy; {YEAR} {ORG}</p>
  </div>
</footer>"""


BASE_SCRIPT = """<script>
/* GitHub Pages serves this page for any missing URL, at any depth. Point relative links at the site root. */
(function () {
  var b = "/";
  if (/\\.github\\.io$/i.test(location.hostname)) {
    var seg = location.pathname.split("/")[1];
    if (seg) b = "/" + seg + "/";
  }
  var el = document.createElement("base");
  el.href = b;
  document.head.appendChild(el);
  document.addEventListener("DOMContentLoaded", function () {
    var here = location.href.split("#")[0];
    document.querySelectorAll('a[href^="#"]').forEach(function (a) { a.setAttribute("href", here + a.getAttribute("href")); });
  });
})();
</script>"""


PRELOAD = ('<link rel="preload" href="{n}" as="font" type="font/woff2" crossorigin>\n'
           '<link rel="preload" href="{s}" as="font" type="font/woff2" crossorigin>')


def page(path, title, description, body, cur=None, schema=None, robots=None, head_extra="", absolute=False):
    cur = path if cur is None else cur
    a = lambda t: href(t, cur, absolute)
    canonical = BASE + (path if path != "404.html" else "")
    schema_tags = "".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in (schema or []))
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
{head_extra}
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>document.documentElement.classList.add("js")</script>
<title>{title}</title>
<meta name="description" content="{description}">
{f'<meta name="robots" content="{robots}">' if robots else ''}
{'' if path == '404.html' else f'<link rel="canonical" href="{canonical}">'}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{ORG}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:image" content="{BASE}assets/img/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b1322">
<link rel="icon" href="{a('assets/img/favicon.svg')}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{a('assets/img/apple-touch-icon.png')}">
{PRELOAD.format(n=a('assets/fonts/newsreader.woff2'), s=a('assets/fonts/schibsted-grotesk.woff2')) if MODE != "preview" else ""}
<link rel="stylesheet" href="{a('assets/css/site.css')}">
{schema_tags}
</head>
<body>
{header(cur, absolute)}
<main id="main">
{body}
</main>
{footer(cur, absolute)}
<script src="{a('assets/js/site.js')}"></script>
</body>
</html>
"""
    html = re.sub(r"\n{3,}", "\n\n", html)
    if MODE == "artifact":
        html = concept_version(html)
    dest = OUT / (path + "index.html" if path == "" or path.endswith("/") else path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html)


def concept_version(html):
    """Artifact preview: label every page as a concept and switch off contact actions."""
    note = ('<div class="concept-bar" id="concept" role="note"><div class="wrap"><strong>Design concept for review.</strong> '
            'This is not yet a live website, so contact links are turned off.</div></div>')
    html = re.sub(r'<a([^>]*?) href="[^"]*" data-m=', r'<a\1 href="#concept" data-off data-m=', html)
    html = re.sub(r'<link rel="canonical"[^>]*>\n?', '', html)
    html = re.sub(r'<script type="application/ld\+json">.*?</script>', '', html, flags=re.S)
    html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">', 1)
    html = html.replace('<a class="skip" href="#main">Skip to content</a>', '<a class="skip" href="#main">Skip to content</a>\n' + note, 1)
    html = re.sub(r'<title>(.*?)</title>', r'<title>Concept: \1</title>', html, count=1)
    return html


def crumbs_schema(trail):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p}
                                for i, (p, n) in enumerate(trail)]}


def page_head(cur, trail, h1, lede, extra=""):
    items = "".join(f'<li><a href="{href(p, cur)}">{n}</a></li>' for p, n in trail[:-1])
    items += f'<li aria-current="page">{trail[-1][1]}</li>'
    return f"""<section class="page-head">
  <img class="plate" src="{href('assets/img/state-microprint.svg', cur)}" alt="" width="412" height="468">
  <div class="wrap">
    <ol class="crumbs" aria-label="Breadcrumb">{items}</ol>
    <h1>{h1}</h1>
    <p class="lede">{lede}</p>{extra}
  </div>
</section>"""


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def ol(items):
    return "<ol>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def laws(rows):
    return '<dl class="laws">' + "".join(f"<div><dt>{n}<cite>{c}</cite></dt><dd>{t}</dd></div>" for n, c, t in rows) + "</dl>"


def faqs(items):
    return "".join(f"<details><summary>{q}</summary><div><p>{a}</p></div></details>" for q, a in items)


def help_panel():
    name, phone, tel = HELP["lrs"]
    return f"""<div class="panel" id="help">
  <h2>Need a lawyer now?</h2>
  <p>Lawyer referral services certified by the State Bar of California can connect you with an attorney who handles consumer cases. Call the State Bar to find one near you.</p>
  <a class="btn btn-act" href="{tel}">Call {phone}</a>
</div>"""


def nav_list(title, items):
    lis = "".join(f'<li><a href="{h}"{r}>{t}</a></li>' for h, t, r in items)
    return f'<nav aria-label="{title}"><h2>{title}</h2><ul>{lis}</ul></nav>'


def toc(sections):
    return nav_list("On this page", [(f"#{i}", t, "") for i, t, *_ in sections])


def interior(path, title, description, h1, lede, sections, trail, aside="", schema=None, show_toc=True, note=True, after_toc=""):
    body_sections = "".join(
        f'<section id="{i}" aria-labelledby="{i}-h"><h2 id="{i}-h">{t}</h2>{h}</section>' for i, t, h in sections)
    aside_html = aside + (toc(sections) if show_toc and len(sections) > 2 else "") + after_toc
    updated = (f'<p class="updated">Last updated {UPDATED}. This page is general information, not legal advice. '
               'Laws change, and every situation is different.</p>') if note else ""
    body = f"""{page_head(path, trail, h1, lede)}
<div class="wrap layout">
  <article class="article">{body_sections}{updated}</article>
  <aside class="aside" aria-label="More"><div class="aside-inner">{aside_html}</div></aside>
</div>"""
    page(path, title, description, body, schema=[crumbs_schema(trail)] + (schema or []))


# ------------------------------------------------------------------ art

def city_marks():
    """Major cities: a dot, a hairline leader, and an italic label set in open water or open land."""
    C = CITIES
    def dot(k):
        x, y = C[k]
        return f'<circle class="dot" cx="{x}" cy="{y}" r="2.1"/>'
    sx, sy = C["sacramento"]
    marks = [
        # (leader points, label x, label y, anchor, text)
        ("sanfrancisco", f"{C['sanfrancisco'][0] - 3.5},{C['sanfrancisco'][1]} 46,{C['sanfrancisco'][1]}", 43, C["sanfrancisco"][1] + 3.4, "end", "San Francisco"),
        ("sanjose", f"{C['sanjose'][0] - 3.5},{C['sanjose'][1]} 46,{C['sanjose'][1]}", 43, C["sanjose"][1] + 3.4, "end", "San Jose"),
        ("losangeles", f"{C['losangeles'][0] - 2.5},{C['losangeles'][1] + 2.5} 226,401", 223, 404.5, "end", "Los Angeles"),
        ("sandiego", f"{C['sandiego'][0] - 3},{C['sandiego'][1] + 2} 271,452.5", 268, 455.6, "end", "San Diego"),
    ]
    out = []
    for k, pts, lx, ly, anchor, name in marks:
        out.append(f'<polyline class="lead" points="{pts}"/>{dot(k)}'
                   f'<text class="city" x="{lx}" y="{ly:.1f}" text-anchor="{anchor}">{name}</text>')
    ex = 194
    out.append(f'<polyline class="lead" points="{sx + 12},{sy} {ex},{sy} {ex},{sy - 56}"/>'
               f'<text class="place" x="{ex}" y="{sy - 78}">Sacramento</text>'
               f'<text class="coords" x="{ex}" y="{sy - 65}">State capital&#8195;38.58&#176; N&#8195;121.49&#176; W</text>')
    return "".join(out)


def engraving(cur=""):
    """The hero: California engraved in the names of its consumer laws, one line of type along each
    line of latitude. The type is drawn once, as an image, so the page stays smooth. Light moves over it
    instead: a glint that passes every few seconds and a lens of brighter type under the pointer."""
    sx, sy = CITIES["sacramento"]
    base = href("assets/img/hero-microprint.svg", cur)
    lit = href("assets/img/hero-microprint-lit.svg", cur)
    return f"""<figure class="engraving">
  <img class="mp mp-base" src="{base}" alt="" width="412" height="468" fetchpriority="high">
  <div class="sweep" aria-hidden="true"><img src="{lit}" alt="" width="412" height="468"></div>
  <div class="lens" aria-hidden="true"><img src="{lit}" alt="" width="412" height="468"></div>
  <svg class="overlay" viewBox="-6 -4 412 468" role="img" aria-labelledby="map-title">
    <title id="map-title">California engraved in the names of the state's consumer protection laws, with Sacramento, San Francisco, San Jose, Los Angeles, and San Diego marked.</title>
    <path class="coast" pathLength="1" d="{CA['full']}"/>
    <g class="pin" aria-hidden="true">{city_marks()}</g>
    <g class="pin-star"><path class="gap" d="{star(sx, sy, 10.5)}"/><path class="star" d="{star(sx, sy, 7.4)}"/></g>
  </svg>
</figure>"""


def rosette():
    return '<div class="rosette-layer" aria-hidden="true"><svg class="guilloche-rosette" data-guilloche="rosette" viewBox="0 0 800 800"></svg></div>'


def capitol_svg():
    """Line engraving of a capitol dome for the Lobby Day panel."""
    cols = "".join(f'<path d="M{x} 128v58"/>' for x in range(156, 290, 13))
    drum = "".join(f'<path d="M{x} 76v24"/>' for x in range(178, 266, 9))
    wins = "".join(f'<rect x="{x}" y="{y}" width="7" height="11"/>' for x in list(range(52, 140, 15)) + list(range(306, 394, 15)) for y in (134, 160))
    ribs = "".join(f'<path d="M220 30Q{220 + (x - 220) * .55:.0f} 34 {x} 72"/>' for x in (186, 200, 240, 254))
    return f"""<svg class="capitol" viewBox="0 0 440 204" fill="none" stroke="currentColor" stroke-width="1" aria-hidden="true">
<path d="M6 200h428M16 194h408M28 188h384"/><path d="M40 188V122h360v66"/><path d="M40 122h360"/>
<path d="M146 122l74-24 74 24"/><path d="M160 118l60-19 60 19"/>{cols}{wins}
<path d="M168 100h104v-4H168zM172 96V74h96v22"/>{drum}<path d="M170 74h100"/>
<path d="M176 72C176 44 196 30 220 30s44 14 44 42"/>{ribs}
<path d="M211 30V16h18v14M209 16h22M213 16c0-6 3-9 7-9s7 3 7 9M220 7V1"/>
</svg>"""


# ------------------------------------------------------------------ pages

def build_home():
    cur = ""
    a = lambda t: href(t, cur)
    if DIRECTORY_ON:
        hero_actions = f'<a class="btn btn-act" href="{a("directory/")}">Find an attorney</a>\n        <a class="tlink" href="{a("attorneys/")}">For Attorneys</a>'
        californians = f"""<div class="side-c">
    <h2>For Californians</h2>
    <p class="intro">Find a California attorney who represents consumers, by ZIP code and area of practice.</p>
    {dir_form("", compact=True, action=a('directory/'))}
    <div class="actions"><a class="tlink" href="{a('directory/')}">See all {len(ATTORNEYS)} attorneys</a><a class="tlink" href="{a('directory/#help')}">Need help now?</a></div>
  </div>"""
        listing_perk = f"<li>A listing in the {DIRECTORY}</li>"
    else:
        hero_actions = f'<a class="btn btn-act" href="{a("attorneys/")}">For Attorneys</a>'
        californians = listing_perk = ""
    commitments = [
        ("Educate", "Public education for consumers, and programs that keep attorneys current on California law.", "news/", "Read the journal"),
        ("Advocate", "A steady voice in Sacramento for strong consumer protection, and against efforts to weaken it.", "advocacy/", "Our advocacy"),
        ("Litigate", "Support for cases that matter beyond one client, from help on appeal to a planned litigation fund.", "attorneys/", "For Attorneys"),
        ("Uphold", "A code of conduct that puts clients first, so attorneys meet the standard they ask of others.", "about/#ethics", "Our standards"),
    ]
    rows = "".join(f'<li><h3 class="word">{w}</h3><p>{d}</p><a class="tlink" href="{a(l)}">{lt}</a></li>' for w, d, l, lt in commitments)
    ledger = []
    for yr, kind, title, desc in TIMELINE:
        mark = diamond("#c9a86c") if kind == "added" else '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M6 1l5 5-5 5-5-5z" fill="none" stroke="currentColor"/></svg>'
        tag = "Protection added" if kind == "added" else "Rules changed"
        ledger.append(f'<li class="{kind}"><span class="dot" aria-hidden="true"></span><div class="yr">{yr}</div>'
                      f'<div><h3>{title}</h3><p>{desc}</p></div><div class="kind">{mark}{tag}</div></li>')
    body = f"""<section class="hero" aria-labelledby="hero-h">
  <div class="wrap">
    <div>
      <h1 id="hero-h">Protecting the laws that protect Californians.</h1>
      <p class="lede">An association of California consumer attorneys and advocates, formed to defend the rights the state's consumer laws guarantee.</p>
      <div class="actions">
        {hero_actions}
      </div>
    </div>
    {engraving()}
  </div>
  <div class="hero-rule">{microline()}</div>
</section>

<section class="section tint" aria-labelledby="work-h">
  <div class="wrap">
    <h2 id="work-h" class="sr-only">What the association does</h2>
    <p class="statement">California wrote some of the strongest consumer laws in the country. They hold only as long as someone is willing to defend them.</p>
    <ul class="commitments">{rows}</ul>
  </div>
</section>

<section class="diptych{'' if DIRECTORY_ON else ' solo'}" aria-label="Where to start">
  {californians}
  <div class="side-a">
    {rosette()}
    <h2>For Attorneys</h2>
    <p class="intro">The association is forming its first circle of members, consumer attorneys who want a shared voice in Sacramento.</p>
    <ul class="marks"><li>Coalition advocacy and a seat at Lobby Day</li><li>Help with appeals and depublication requests</li><li>Programs, mentorship, and a pro bono network</li>{listing_perk}</ul>
    <div class="actions"><a class="btn btn-outline" href="{a('get-involved/#membership')}">Founding Membership</a><a class="tlink" href="{a('attorneys/')}">Member benefits</a></div>
  </div>
</section>

<section class="section dark" aria-labelledby="ledger-h">
  <div class="wrap">
    <div class="section-head">
      <h2 id="ledger-h">Fifty years of protections, each one won in Sacramento.</h2>
      <p>And each one can be changed there. A filled diamond marks a protection added, an open one a change to the rules.</p>
    </div>
    <div class="ledger-wrap" id="ledger"><span class="ledger-line" aria-hidden="true"></span><ol class="ledger" aria-label="Timeline of California consumer law">{''.join(ledger)}</ol></div>
  </div>
</section>

<section class="section white" aria-labelledby="biz-h">
  <div class="wrap business">
    <h2 id="biz-h" class="big">Consumer protection protects honest businesses too.</h2>
    <p class="body">Strong consumer laws protect honest businesses, investors, and lenders from competitors who cut corners. When enforcement is weak, markets turn unfair and trust breaks down. Our members help keep business fair and open for everyone.</p>
  </div>
</section>

<section class="section section-tight tint" aria-labelledby="lobby-h">
  <div class="wrap lobby">
    {capitol_svg()}
    <div>
      <h2 id="lobby-h">Sacramento Lobby Day</h2>
      <span class="when">Date to be announced</span>
      <p>Members, partners, legal experts, and affected consumers will meet lawmakers at the Capitol to make the case for strong consumer protection.</p>
      <a class="tlink" href="{a('advocacy/#lobby-day')}">About Lobby Day</a>
    </div>
  </div>
</section>

<section class="section dark invite" aria-labelledby="invite-h">
  <div class="wrap">
    <div class="section-head">
      <h2 id="invite-h">Join in the founding year.</h2>
      <p>The association is taking shape now. The people who join first will set its course.</p>
    </div>
    <div class="ways3">
      <div><h3>Founding Membership</h3><p>Consumer attorneys can apply now. Levels and dues will be announced as enrollment opens.</p>{mail("Apply by email", "Founding Membership", "", "tlink")}</div>
      <div><h3>Support the work</h3><p>Gifts will fund consumer education, advocacy, and cases that matter beyond a single client.</p><a class="tlink" href="{a('get-involved/#support')}">Ways to give</a></div>
      <div><h3>The journal</h3><p>Notes on California consumer law, Lobby Day, and events, sent a few times a year.</p><a class="tlink" href="{a('get-involved/#journal')}">Join the list</a></div>
    </div>
  </div>
</section>"""
    schema = [{"@context": "https://schema.org", "@type": "Organization", "name": ORG, "alternateName": "CCPAA",
               "url": BASE, "logo": BASE + "assets/img/logo.svg",
               "areaServed": {"@type": "State", "name": "California"}}]
    page("", f"{ORG} | Protecting the laws that protect Californians",
         "An association of California consumer attorneys and advocates defending the state's consumer protection laws through education, advocacy, and support for legal action.",
         body, schema=schema)


AREA_NAME = dict(AREAS)


def dir_form(cur, compact=False, action=None):
    """ZIP and practice-area search. On the directory page it filters the listings in place;
    on the homepage (compact) it sends the search to the directory page."""
    sfx = "-c" if compact else ""
    opts = "".join(f'<option value="{k}">{v}</option>' for k, v in AREAS)
    act = f' action="{action}"' if action else ""
    status = "" if compact else f'<p class="dir-status" id="dir-status" role="status" aria-live="polite">{len(ATTORNEYS)} attorneys, listed by last name. Enter a ZIP code to see the nearest first.</p>'
    return f"""<form class="dir{' dir-compact' if compact else ''}"{act} method="get" novalidate role="search" aria-label="Search the {DIRECTORY}"{'' if compact else ' id="dir-search"'} data-zips="{href('assets/data/ca-zips.js', cur)}">
  <div class="dir-row">
    <div class="dir-zip"><label for="d-zip{sfx}">ZIP code</label><input id="d-zip{sfx}" name="zip" type="text" inputmode="numeric" autocomplete="postal-code" maxlength="5" spellcheck="false"></div>
    <div><label for="d-area{sfx}">Area of practice</label><select id="d-area{sfx}" name="area"><option value="">All Areas</option>{opts}</select></div>
    <div class="dir-go"><button class="btn btn-act" type="submit">Search</button></div>
  </div>
  {status}
</form>"""


def _last(name):
    return name.replace(".", "").split()[-1].lower()


def listing(x, cur):
    areas = "".join(f"<li>{AREA_NAME[a]}</li>" for a in x["areas"])
    langs = f'<p class="lst-lang">Also speaks {" and ".join(x["langs"])}</p>' if x["langs"] else ""
    note = f'<span class="lst-tag">{x["note"]}</span>' if x["note"] else ""
    phone = (f'<a class="lst-phone" href="tel:+1{x["phone"].replace("-", "")}">{x["phone"]}</a>' if x["phone"] else "")
    return (f'<li class="lst" data-lat="{x["lat"]}" data-lon="{x["lon"]}" data-areas="{" ".join(x["areas"])}">'
            f'<div class="lst-main"><h3>{x["name"]}</h3><p class="lst-firm">{x["firm"]}{note}</p>'
            f'<p class="lst-place"><span>{x["city"]}</span><span class="lst-dist"></span></p>'
            f'<ul class="lst-areas" aria-label="Areas of practice">{areas}</ul>{langs}</div>'
            f'<div class="lst-act">{mail_to("Email", x["m"], "Question from the Consumer Protection Attorney Directory", cur, "btn btn-line")}{phone}'
            f'<p class="lst-bar">State Bar #{x["bar"]}</p></div></li>')


def build_directory():
    p = "directory/"
    a = lambda t: href(t, p)
    trail = [("", "Home"), (p, "Attorney Directory")]
    rows = "".join(listing(x, p) for x in sorted(ATTORNEYS, key=lambda x: (_last(x["name"]), x["name"])))
    body = f"""{page_head(p, trail, DIRECTORY, 'California attorneys who represent consumers. Search by ZIP code and area of practice.')}
<section class="section tint" aria-labelledby="search-h">
  <div class="wrap dir-layout">
    <div>
      <h2 id="search-h">Search the directory</h2>
      {dir_form(p)}
      <noscript><p class="dir-status">Search needs JavaScript. Every attorney is listed below by last name.</p></noscript>
      <ol class="listings" id="listings" aria-label="Attorneys">{rows}</ol>
      <p class="dir-fine">Many consumer attorneys take cases anywhere in California, so a lawyer farther away may still be able to help. Listings are information only. The association does not refer cases or recommend any attorney, and you can confirm an attorney's license with the State Bar of California.</p>
    </div>
    <aside class="aside" aria-label="Help now">
      {help_panel()}
    </aside>
  </div>
</section>
<section class="section white" aria-labelledby="listing-h">
  <div class="wrap section-head">
    <div><h2 id="listing-h">For Attorneys</h2>
    <p class="dir-note">California attorneys who represent consumers can ask to be listed, or send a correction to a listing.</p></div>
    <div class="actions">{mail("Request a listing", "Directory listing request", p, "btn btn-act")}<a class="tlink" href="{a('attorneys/')}">Founding Membership</a></div>
  </div>
</section>"""
    page(p, f"{DIRECTORY} | {ORG}",
         "Find a California consumer protection attorney by ZIP code and area of practice, including Lemon Law, Auto Sales Fraud, Consumer Collection Defense, and Credit and Banking.",
         body, schema=[crumbs_schema(trail)])


def build_attorneys():
    p = "attorneys/"
    sections = [
        ("membership", "Founding Membership",
         "<p>The association is forming its first circle of members, consumer attorneys from across California who want a shared voice in Sacramento, support when good law is at risk, and colleagues who practice to the same standard.</p>"
         "<p>Membership levels and dues will be announced as enrollment opens. Founding members can apply now by email.</p>"
         f'<div class="actions" style="margin-top:28px">{mail("Apply for Founding Membership", "Founding Membership", p, "btn btn-act")}</div>'),
        ("benefits", "What members can expect", laws([
            ("A voice in Sacramento", "Advocacy", "Coalition advocacy on the bills that shape consumer practice, and a seat at Lobby Day."),
            ("Programs and continuing education", "Education", "Workshops, seminars, and conferences on California consumer law, with the association working toward MCLE credit."),
            ("Appeals and depublication support", "Litigation", "A legal resource center and a panel of experienced appellate attorneys to help with depublication letters, appeals, and other challenges to pro-consumer rulings."),
            ("A litigation fund", "Planned", "Support for Song-Beverly and Consumers Legal Remedies Act cases with broader implications for consumers."),
            ("Mentorship and a pro bono network", "Community", "Experienced practitioners paired with attorneys newer to the field, and attorneys willing to help consumers with limited means."),
            ("Research and policy", "Insight", "Tracking of consumer complaints, outcomes, and legislative trends, with policy briefs on emerging issues."),
        ])),
    ] + ([
        ("directory", DIRECTORY,
         f"<p>The directory helps consumers find California attorneys who represent them, searchable by ZIP code and area of practice. Any California consumer attorney can ask to be listed or send a correction.</p>"
         f'<div class="actions" style="margin-top:24px">{mail("Request a listing", "Directory listing request", p, "btn btn-act")}<a class="tlink" href="{href("directory/", p)}">See the directory</a></div>'),
    ] if DIRECTORY_ON else []) + [
        ("ethics", "Ethical standards",
         "<p>The association is developing a code of conduct for consumer protection attorneys, modeled on established national guidelines for consumer and class action practice. It will address these commitments.</p>"
         + ul(["Putting clients' interests first in every decision.", "Fair, transparent fees, explained in writing.",
               "Avoiding and disclosing conflicts of interest.", "Clear, timely communication with clients.",
               "Peer review and accountability for members."])),
    ]
    aside = f"""<div class="panel"><h2>Founding Membership</h2><p>Tell us about your practice. We will be in touch as enrollment opens.</p>
{mail("Apply by email", "Founding Membership", p, "btn btn-act")}</div>"""
    interior(p, f"For Attorneys | {ORG}",
             "Founding Membership for California consumer protection attorneys: advocacy, programs, appellate support, mentorship"
             + (", and the Consumer Protection Attorney Directory." if DIRECTORY_ON else ", and a pro bono network."),
             "For Attorneys",
             "A statewide circle of consumer protection attorneys, working to strengthen California's consumer laws and to hold the profession to a high standard.",
             sections, [("", "Home"), (p, "For Attorneys")], aside=aside, note=False)


def build_advocacy():
    p = "advocacy/"
    sections = [
        ("priorities", "What we stand for", laws([
            ("Defend the lemon law and the Consumers Legal Remedies Act", "Core statutes", "These laws are the backbone of consumer protection in California, and they face pressure every session."),
            ("Protect fee-shifting", "Access to justice", "Laws that make a business that loses pay the consumer's attorney's fees are what let ordinary people bring a case. We oppose bills that would limit them."),
            ("Push back on efforts to weaken consumer protection", "Opposition", "We study the arguments for rolling protections back and answer them with evidence."),
            ("Support strong public enforcement", "Enforcement", "Agencies like the Attorney General and the DFPI need the authority and resources to act."),
            ("Defend pro-consumer rulings", "Appellate", "We help attorneys with depublication requests and appeals when good law is at risk."),
        ])),
        ("recent", "Recent changes in Sacramento",
         "<p>Recent years show how quickly the rules can move.</p>"
         + ul([
             "<strong>AB 1755 (2024) and SB 26 (2025)</strong> created new lemon law procedures, then made them opt-in for manufacturers.",
             "<strong>The CARS Act</strong> gave car buyers new protections from October 1, 2026.",
             "<strong>The Honest Pricing Law</strong> required most businesses to include mandatory fees in advertised prices from July 1, 2024.",
             "<strong>SB 1061</strong> kept medical debt off California credit reports from January 1, 2025.",
         ])
        ),
        ("lobby-day", "Sacramento Lobby Day",
         "<p>Once a year, members, partner organizations, legal experts, and consumers who have been affected will meet lawmakers at the Capitol to show broad support for consumer protection and press for specific bills. Participants get talking points and materials ahead of time, and meetings are scheduled with key legislators.</p>"
         f'<p><strong>Date to be announced.</strong> <a href="{href("get-involved/#journal", p)}">Join the list</a> to hear first.</p>'),
        ("help", "How you can help", ul([
            "<strong>Contact your legislators.</strong> You can look up your Assembly member and state senator on the California Legislature's website.",
            "<strong>Share your story.</strong> Real experiences show lawmakers why these laws matter. Please leave out confidential details.",
            "<strong>Write a letter to the editor</strong> when consumer protection is in the news.",
            "<strong>Share what you learn</strong> on social media, and point people to these guides.",
        ]) + f'<div class="actions" style="margin-top:28px">{mail("Share your story", "My consumer story", p, "btn btn-act")}</div>'),
    ]
    aside = f"""<div class="panel"><h2>Stay in the loop</h2><p>Hear when consumer protection bills move and when Lobby Day is set.</p>
<a class="btn btn-act" href="{href('get-involved/#journal', p)}">Join the list</a></div>"""
    interior(p, f"Advocacy | {ORG}",
             "How the association defends California's consumer protection laws: priorities, Sacramento Lobby Day, and ways you can help.",
             "Advocacy",
             "California's consumer laws were written in Sacramento, and they can be rewritten there. We work to keep them strong.",
             sections, [("", "Home"), (p, "Advocacy")], aside=aside, note=False)


JOURNAL = ROOT / "src/journal"


def load_journal():
    """PDF updates added by tools/journal_mail.py, newest first."""
    items = []
    for f in sorted((JOURNAL / "entries").glob("*.json")):
        x = json.loads(f.read_text())
        if (JOURNAL / "pdfs" / x["pdf"]).exists():
            items.append(x)
    return sorted(items, key=lambda x: (x["date"], x["title"]), reverse=True)


def _month(d):
    return datetime.date.fromisoformat(d).strftime("%B %Y")


def _long(d):
    t = datetime.date.fromisoformat(d)
    return f"{t.strftime('%B')} {t.day}, {t.year}"


def topic_key(t):
    return " ".join(t.lower().split())


def topic_links(topics, cur):
    if not topics:
        return ""
    links = "".join(f'<li><a href="{href("news/", cur)}?topic={quote(topic_key(t))}">{html.escape(t)}</a></li>' for t in topics)
    return f'<ul class="topic-links" aria-label="Topics">{links}</ul>'


def journal_items():
    posts = [dict(slug=x["slug"], title=x["title"], date=x["date"], summary=x["summary"], topics=x.get("topics", []),
                  kind="post", text=re.sub(r"<[^>]+>", " ", x["body"])) for x in POSTS]
    pdfs = [dict(x, kind="pdf") for x in load_journal()]
    return sorted(posts + pdfs, key=lambda x: (x["date"], x["title"]), reverse=True)


def build_news():
    p = "news/"
    a = lambda t: href(t, p)
    items = journal_items()
    # topics, counted case-insensitively and shown as first written
    topics = {}
    for x in items:
        for t in x["topics"]:
            k = topic_key(t)
            topics.setdefault(k, [t[:1].upper() + t[1:], 0])[1] += 1
    chips = "".join(f'<button type="button" class="topic" aria-pressed="false" data-topic="{html.escape(k)}">{html.escape(v[0])}<span class="n" aria-hidden="true">{v[1]}</span></button>'
                    for k, v in sorted(topics.items(), key=lambda kv: (-kv[1][1], kv[0])))
    rows = []
    for x in items:
        tk = "|".join(topic_key(t) for t in x["topics"])
        tag = '<span class="j-kind">PDF</span>' if x["kind"] == "pdf" else ""
        rows.append(f'<li data-slug="{x["slug"]}" data-topics="{html.escape(tk)}"><time datetime="{x["date"]}">{_month(x["date"])}</time>'
                    f'<div><h3><a href="{a("news/" + x["slug"] + "/")}">{html.escape(x["title"])}</a>{tag}</h3>'
                    f'<p>{html.escape(x["summary"])}</p><p class="j-hit" hidden></p>{topic_links(x["topics"], p)}</div></li>')
    events = [("Sacramento Lobby Day", "Members, partners, and affected consumers meet lawmakers at the Capitol.", "advocacy/#lobby-day"),
              ("Know-your-rights webinars", "Free online sessions for consumers on car buying, lemon law, collection defense, and more.", None),
              ("Programs for attorneys", "Workshops and seminars on California consumer law practice.", "attorneys/#benefits")]
    ev = "".join(f'<li><span class="when">Date to be announced</span><div><h3>{t}</h3><p>{d}</p>{f"""<p style="margin-top:14px"><a class="tlink" href="{a(l)}">Learn more</a></p>""" if l else ""}</div></li>' for t, d, l in events)
    trail = [("", "Home"), (p, "Journal")]
    n = len(items)
    body = f"""{page_head(p, trail, 'Journal', 'News releases from the association and plain-language explainers on changes to California consumer law.')}
<section class="section" aria-labelledby="posts-h"><div class="wrap">
  <div class="section-head"><h2 id="posts-h">Latest</h2><p>Explainers are general information, not legal advice.</p></div>
  <form class="jsearch" id="j-search" role="search" novalidate data-index="{a('news/search-index.js')}">
    <label for="j-q">Search the journal</label>
    <div class="jsearch-row"><input id="j-q" name="q" type="search" autocomplete="off" spellcheck="false"><button class="btn btn-act" type="submit">Search</button></div>
    {f'<div class="topics" role="group" aria-label="Filter by topic">{chips}</div>' if chips else ''}
    <p class="j-status" id="j-status" role="status" aria-live="polite">{n} {'entry' if n == 1 else 'entries'}, newest first.</p>
  </form>
  <ul class="posts" id="j-list">{''.join(rows)}</ul>
</div></section>
<section class="section white" aria-labelledby="events-h"><div class="wrap">
  <div class="section-head"><h2 id="events-h">Events</h2><p>Dates will be posted here first. <a href="{a('get-involved/#journal')}">Join the list</a> to hear when they are set.</p></div>
  <ul class="posts">{ev}</ul>
</div></section>"""
    page(p, f"Journal | {ORG}", "News releases from the California Consumer Protection Attorneys Association and explainers on changes to California consumer law.",
         body, schema=[crumbs_schema(trail)])
    # search index: full text for each entry, loaded when someone first searches
    index = {x["slug"]: " ".join([x["title"], x["summary"], " ".join(x["topics"]), x.get("text", "")])[:40000] for x in items}
    (OUT / "news" / "search-index.js").write_text("window.JOURNAL_INDEX=" + json.dumps(index, ensure_ascii=False, separators=(",", ":")) + ";\n")

    for x in POSTS:
        pp = "news/" + x["slug"] + "/"
        t2 = [("", "Home"), ("news/", "Journal"), (pp, x["title"])]
        body = f"""{page_head(pp, t2, x['title'], x['summary'], f'<p class="byline"><time datetime="{x["date"]}">{x["when"]}</time></p>')}
<article class="wrap"><div class="prose">{x['body']}
{topic_links(x.get('topics', []), pp)}
<p style="margin-top:48px"><a class="tlink" href="{href('news/', pp)}">All journal entries</a></p></div></article>"""
        page(pp, f"{x['title']} | CCPAA", x["summary"], body,
             schema=[crumbs_schema(t2), {"@context": "https://schema.org", "@type": "NewsArticle", "headline": x["title"],
                                         "datePublished": x["date"], "author": {"@type": "Organization", "name": ORG}}])

    for x in load_journal():
        pp = "news/" + x["slug"] + "/"
        t2 = [("", "Home"), ("news/", "Journal"), (pp, x["title"])]
        pages = x.get("pages")
        size = f'<span class="pdf-size">PDF{f", {pages} page" + ("s" if pages != 1 else "") if pages else ""}</span>'
        body = f"""{page_head(pp, t2, html.escape(x['title']), html.escape(x['summary']), f'<p class="byline"><time datetime="{x["date"]}">{_long(x["date"])}</time></p>')}
<article class="wrap"><div class="pdf-doc">
  <div class="actions"><a class="btn btn-act" href="{x['pdf']}">Open the PDF</a>{size}</div>
  <object class="pdf-frame" data="{x['pdf']}" type="application/pdf" aria-label="{html.escape(x['title'])}"><p class="pdf-fallback">This browser can't show the PDF on the page. Use Open the PDF above.</p></object>
  {topic_links(x['topics'], pp)}
  <p style="margin-top:40px"><a class="tlink" href="{href('news/', pp)}">All journal entries</a></p>
</div></article>"""
        page(pp, f"{x['title']} | CCPAA", x["summary"], body,
             schema=[crumbs_schema(t2), {"@context": "https://schema.org", "@type": "NewsArticle", "headline": x["title"],
                                         "datePublished": x["date"], "author": {"@type": "Organization", "name": ORG}}])
        shutil.copy2(JOURNAL / "pdfs" / x["pdf"], OUT / "news" / x["slug"] / x["pdf"])

    # take down pages for updates that were removed
    keep = {x["slug"] for x in items}
    for d in (OUT / "news").iterdir():
        if d.is_dir() and d.name not in keep:
            shutil.rmtree(d)


def build_get_involved():
    p = "get-involved/"
    if DIRECTORY_ON:
        help_line = f'If you need help with a legal problem, <a href="{href("directory/#help", p)}">the Attorney Directory page</a> explains how to reach a lawyer referral service certified by the State Bar.'
    else:
        _, phone, tel = HELP["lrs"]
        help_line = f'If you need help with a legal problem, call the State Bar of California at <a href="{tel}">{phone}</a> to reach a certified lawyer referral service.'
    trail = [("", "Home"), (p, "Get involved")]
    ways = [
        ("membership", "Founding Membership", "Consumer attorneys across California can apply to be among the association's first members. Membership levels will be announced as enrollment opens.",
         mail("Apply by email", "Founding Membership", p, "btn btn-act")),
        ("support", "Support the work", "Gifts will fund consumer education, advocacy in Sacramento, and support for cases that matter beyond a single client. Online giving is being set up.",
         mail("Ask about giving", "Supporting the association", p, "tlink")),
        ("journal", "The journal", "Notes on California consumer law, Lobby Day, and events, sent a few times a year. Until online sign-up opens, email us to be added.",
         mail("Join the list", "Add me to the journal", p, "tlink")),
        ("partner", "Partner with us", "Consumer groups, community organizations, bar associations, and public agencies that share these goals are invited to work with the association.",
         mail("Start a conversation", "Partnership", p, "tlink")),
        ("story", "Share your story", "Real experiences help lawmakers see why consumer laws matter. Please leave out confidential details. The association can't give legal advice or take individual cases.",
         mail("Share your story", "My consumer story", p, "tlink")),
    ]
    items = "".join(f'<li id="{i}"><h2>{t}</h2><p>{d}</p><div class="act">{c}</div></li>' for i, t, d, c in ways)
    body = f"""{page_head(p, trail, 'Get involved', 'The association is in its founding year. Whether you practice consumer law, care about fair markets, or were wronged by a business, there is a place for you.')}
<section class="section"><div class="wrap"><ul class="ways">{items}</ul>
<div class="section-head" style="margin:clamp(72px,7vw,110px) 0 0"><div><h2 id="contact">Contact</h2><p class="contact-line">{mail(None, "", p)}</p></div>
<p>{help_line} Contacting the association does not create an attorney-client relationship.</p></div>
</div></section>"""
    page(p, f"Get involved | {ORG}", "Apply for Founding Membership, support the association, join the journal list, partner with us, or share your story.",
         body, schema=[crumbs_schema(trail)])


def build_about():
    p = "about/"
    sections = [
        ("mission", "Our mission",
         "<p>The California Consumer Protection Attorneys Association defends the legal rights of California consumers. We educate consumers and attorneys, advocate for strong consumer protection laws, and support legal action that holds businesses accountable.</p>"
         "<p>We bring together consumer protection attorneys, community and advocacy groups, and public agencies so that, together, we can strengthen and preserve California's consumer protection laws.</p>"),
        ("vision", "Our vision",
         "<p>We envision a California where all consumers are well informed, able to assert their rights, and protected from unfair business practices, and a marketplace that is fair, transparent, and responsive to the people it serves.</p>"),
        ("why", "Why it matters to everyone",
         "<p>Consumer protection law also protects honest businesses, investors, and lenders. Where enforcement is weak, markets turn unstable and unfair, and trust breaks down. History offers many examples of preventable crashes, lost investment, and downturns. Our members help keep business practices fair and open for all.</p>"),
        ("commitments", "Four commitments", laws([
            ("Educate", "Knowledge", "Help consumers and legal professionals understand the rights and remedies California law provides."),
            ("Advocate", "Policy", "Engage in legislative advocacy and public awareness campaigns to strengthen and defend consumer protection."),
            ("Litigate", "Accountability", "Support and coordinate legal action that holds businesses accountable for unfair and deceptive practices."),
            ("Uphold", "Ethics", "Promote the highest ethical standards among consumer attorneys, so they act with integrity and put clients first."),
        ])),
        ("ethics", "Our ethical standards",
         "<p>Consumer attorneys ask courts and lawmakers to hold businesses to high standards, and they should meet high standards themselves. The association is developing a code of conduct, modeled on established national guidelines, that covers fees, conflicts of interest, and communication with clients, backed by peer review.</p>"),
        ("structure", "How we are organized",
         "<p>The association is in its founding stage. As it grows, it will be led by the following.</p>"
         + ul(["A <strong>board of directors</strong> of experienced consumer protection attorneys, leaders from partner organizations, and community representatives.",
               "An <strong>executive director</strong> responsible for day-to-day operations, fundraising, and programs.",
               "<strong>Staff</strong> in legal, communications, and administrative roles.",
               "An <strong>advisory board</strong> of experts in consumer law, policy, and advocacy."])),
        ("partners", "Who we work with",
         "<p>Effective consumer protection takes a united front. The association works alongside consumer and community advocacy groups, attorney membership organizations and bar associations, and public agencies that enforce consumer protection laws.</p>"),
        ("founder", "Founder",
         '<p class="founder-name" style="font-size:clamp(40px,3.6vw,56px)">Daniel T. LeBel</p>'
         "<p>Dan is a San Francisco consumer protection attorney who leads the Consumer Law Practice of Daniel T. LeBel. He has prosecuted complex cases against some of the country's largest corporations, is a member of the National Association of Consumer Advocates, and earned his law degree from UC Law San Francisco in 2006.</p>"),
    ]
    aside = f"""<div class="panel"><h2>The founding year</h2><p>Attorneys, organizations, and supporters can be part of the association from the start.</p>
<a class="btn btn-act" href="{href('get-involved/', p)}">Get involved</a></div>"""
    interior(p, f"About | {ORG}",
             "The mission, vision, commitments, and founder of the California Consumer Protection Attorneys Association.",
             "About the association",
             "A statewide association defending the legal rights of California consumers, founded by consumer protection attorney Daniel T. LeBel.",
             sections, [("", "Home"), (p, "About")], aside=aside, note=False)


def build_404():
    a = lambda t: href(t, "")
    second = f'<a class="tlink" href="{a("directory/")}">Attorney Directory</a>' if DIRECTORY_ON else f'<a class="tlink" href="{a("attorneys/")}">For Attorneys</a>'
    body = f"""<section class="dark lost"><div class="wrap">
  <div>
    <h1>This page isn't on the map.</h1>
    <p class="lede" style="color:var(--ivory-2);max-width:30em;margin:0 0 40px">It may have moved, or the address may be mistyped.</p>
    <div class="actions"><a class="btn btn-act" href="{a('')}">Go to the homepage</a>{second}</div>
  </div>
  <img src="{a('assets/img/state-microprint.svg')}" alt="" width="412" height="468">
</div></section>"""
    page("404.html", f"Page not found | {ORG}", "This page could not be found.", body, cur="", robots="noindex",
         head_extra=BASE_SCRIPT if MODE == "prod" else "")


def build_meta():
    if MODE != "prod":
        return
    paths = [""] + (["directory/"] if DIRECTORY_ON else []) + \
            ["attorneys/", "advocacy/", "news/"] + ["news/" + x["slug"] + "/" for x in journal_items()] + ["get-involved/", "about/"]
    urls = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>2026-11-27</lastmod></url>" for p in paths)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
    (OUT / ".nojekyll").write_text("")


def main():
    if MODE != "prod":
        if OUT.exists():
            shutil.rmtree(OUT)
        shutil.copytree(ROOT / "site/assets", OUT / "assets")
    build_home()
    zips_out = OUT / "assets/data/ca-zips.js"
    if DIRECTORY_ON:
        build_directory()
        zips_out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "src/data/ca-zips.js", zips_out)
    else:
        # Turned off: make sure nothing from an earlier build is still published.
        shutil.rmtree(OUT / "directory", ignore_errors=True)
        zips_out.unlink(missing_ok=True)
        if zips_out.parent.exists() and not any(zips_out.parent.iterdir()):
            zips_out.parent.rmdir()
    build_attorneys()
    build_advocacy()
    build_news()
    build_get_involved()
    build_about()
    build_404()
    build_meta()
    print("built", MODE, "->", OUT)


if __name__ == "__main__":
    main()
