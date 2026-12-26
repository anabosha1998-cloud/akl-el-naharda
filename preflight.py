#!/usr/bin/env python3
"""Pre-publish check. Run from the repo root:  python3 preflight.py

Fails (exit 1) when any page disagrees with its own path on disk:
  * canonical or og:url pointing at another page (audit/canonical-aliases.json lists the
    deliberately merged duplicates, e.g. r/hummus -> r/hommos-tahina)
  * an og:image that is not the page's own share image (recipe pages) or does not exist (other pages)
  * a retired page that is meant to redirect: the only allowed canonicals that point
    somewhere else, listed in SECTION_REDIRECTS below, and only when the page really
    carries a meta refresh to that target
  * internal links that end in /index.html instead of a directory URL
  * a missing twitter/og share tag
  * a section the header menu builds from data.js that has no page on disk
It checks every HTML file in the repo, recipes and section pages alike, so a page generated
into the wrong directory, or a canonical left pointing at the old path, fails here.
`python3 /tmp/gate.py` runs the same checks plus the content ones.
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
fails = []
try:
    ALIASES = json.loads((ROOT / "audit" / "canonical-aliases.json").read_text(encoding="utf-8"))
except Exception:
    ALIASES = {}

# pages retired on purpose: url stays live, canonical points at the page that replaced it.
# nothing else may point its canonical away from its own path.
SECTION_REDIRECTS = {}

def expected(page):
    rel = page.parent.relative_to(ROOT).as_posix()
    rel = "" if rel == "." else rel + "/"
    parts = rel.split("/")
    if parts[0] == "r" and len(parts) > 2 and parts[1] in ALIASES:
        rel = "r/%s/" % ALIASES[parts[1]]["target"]
    if rel.endswith("/") and rel[:-1] in SECTION_REDIRECTS:
        rel = SECTION_REDIRECTS[rel[:-1]]
    return BASE + rel

def og_image_exists(url):
    url = url.split("?")[0].split("#")[0]
    if not url.startswith(BASE):
        return False
    return (ROOT / url[len(BASE):]).is_file()

# specs/ وtools/ مدخلات بناء ومش بتتنشر (deploy_docs بيستثنيهم)، فمش صفحات موقع
pages = sorted(p for p in ROOT.rglob("*.html")
               if "docs" not in p.parts and "specs" not in p.parts and "tools" not in p.parts)
for page in pages:
    name = page.relative_to(ROOT).as_posix()
    h = page.read_text(encoding="utf-8")
    if name != "404.html":
        want = expected(page)
        can = re.search(r'<link rel="canonical" href="([^"]+)"', h)
        ogu = re.search(r'<meta property="og:url" content="([^"]+)"', h)
        if not can or can.group(1) != want:
            fails.append("%s canonical %s, expected %s" % (name, can.group(1) if can else "missing", want))
        if not ogu or ogu.group(1) != want:
            fails.append("%s og:url %s, expected %s" % (name, ogu.group(1) if ogu else "missing", want))
    ogi = re.search(r'<meta property="og:image" content="([^"]+)"', h)
    if not ogi:
        fails.append("%s has no og:image" % name)
    else:
        url = ogi.group(1)
        parts = name.split("/")
        is_recipe = len(parts) == 3 and parts[0] == "r"
        if is_recipe and parts[1] not in ALIASES and ("assets/og/%s.jpg" % parts[1]) not in url:
            fails.append("%s og:image %s is not its own share image" % (name, url))
        if not og_image_exists(url):
            fails.append("%s og:image %s does not exist on disk" % (name, url))
    sec = name[:-len("/index.html")] if name.endswith("/index.html") else ""
    if sec in SECTION_REDIRECTS:
        want = BASE + SECTION_REDIRECTS[sec]
        refresh = re.search(r'<meta http-equiv="refresh" content="0;url=([^"]+)"', h)
        resolved = (page.parent / refresh.group(1)).resolve() if refresh else None
        if not refresh or resolved != (ROOT / SECTION_REDIRECTS[sec]).resolve():
            fails.append("%s is listed as a redirect but does not meta-refresh to %s" % (name, want))
    for m in re.finditer(r'href="([^"]*index\.html[^"]*)"', h):
        fails.append("%s links to %s" % (name, m.group(1)))
    for tag in ('name="twitter:card"', 'name="twitter:title"', 'name="twitter:description"',
                'name="twitter:image"', 'property="og:title"', 'property="og:description"'):
        if tag not in h:
            fails.append("%s has no %s" % (name, tag))

# the header menu builds its section links from data.js, so check the same source
data = (ROOT / "assets" / "data.js").read_text(encoding="utf-8")
slugs = []
for m in re.finditer(r'"slug":"([a-z0-9-]+)"', data):
    if m.group(1) not in slugs:
        slugs.append(m.group(1))
if not slugs:
    fails.append("no section slugs found in assets/data.js")
menu = (ROOT / "assets" / "menu.js").read_text(encoding="utf-8")
for m in re.finditer(r"\{slug:'([a-z0-9-]+)'", menu):
    if m.group(1) not in slugs:
        slugs.append(m.group(1))
for s in slugs:
    if not (ROOT / s / "index.html").is_file():
        fails.append("menu section '%s' has no page at %s/index.html" % (s, s))
# the search page carries its results in the HTML (that is what keeps CLS at zero), so it
# must list exactly the recipes data.js has, in the same order
search = ROOT / "search" / "index.html"
if search.is_file():
    sh = search.read_text(encoding="utf-8")
    ids = re.findall(r'data-fav="([^"]+)"', sh)
    want = re.findall(r'"id":"([^"]+)"', data)
    if ids != want:
        only_page = [i for i in ids if i not in want][:3]
        only_data = [i for i in want if i not in ids][:3]
        fails.append("search/index.html has %d recipe cards but data.js has %d (stale: %s / missing: %s) - run node prerender_search.js"
                     % (len(ids), len(want), only_page, only_data))
# مطبخ الإنقاذ: حالة «مفيش» لازم تبقى رسالة واحدة صريحة. العنوان اللي بيوعد بقايمة
# («أقرب حاجة محتاجة تعديل صغير») كان بيطلع من غير كارت ولا لينك، فممنوع يرجع.
enkaz = (ROOT / "assets" / "enkaz.js").read_text(encoding="utf-8")
PROMISE = "أقرب حاجة محتاجة تعديل صغير"
if PROMISE in enkaz:
    fails.append("assets/enkaz.js: بانل «مفيش» بيرجع عنوان بيوعد بقايمة («%s») - الحالة لازم تبقى رسالة واحدة صريحة" % PROMISE)
if "مفيش ترشيح مناسب للاختيارات دي" not in enkaz:
    fails.append("assets/enkaz.js: رسالة «مفيش ترشيح مناسب للاختيارات دي» مش موجودة")
_m = re.search(r"function emptyHtml\(st, ranked\) \{.*?\n  \}\n", enkaz, re.S)
if not _m:
    fails.append("assets/enkaz.js: مش لاقي دالة emptyHtml")
else:
    _body = _m.group(0)
    if "<ul>" in _body:
        fails.append("assets/enkaz.js: emptyHtml بيرجّع <ul> - بانل «مفيش» مش مكان قايمة")
    for _ret in re.findall(r"return '[^']*enk-empty[^']*'", _body):
        if "<h3>" not in _ret:
            fails.append("assets/enkaz.js: بانل enk-empty من غير عنوان <h3>")

# specs are build input: if one is reachable from the published mirror, that is a leak
if (ROOT / "docs" / "specs").exists():
    fails.append("docs/specs exists - the mirror published the spec folder")
for _p in (ROOT / "docs").rglob("*.json"):
    if _p.name.startswith(("spec_", "qty_")) or "specs" in _p.relative_to(ROOT / "docs").parts:
        fails.append("%s is a spec inside the published mirror" % _p.relative_to(ROOT).as_posix())

print("checked %d page(s), %d menu section(s)" % (len(pages), len(slugs)))
for f in fails[:40]:
    print("FAIL:", f)
print("preflight: %s (%d failures)" % ("FAIL" if fails else "PASS", len(fails)))
sys.exit(1 if fails else 0)
