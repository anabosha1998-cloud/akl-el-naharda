#!/usr/bin/env python3
"""Pre-publish / post-deploy gate.

Local mode (default): every card link resolves to a real page, every recipe in
data.js has a page, every sitemap URL maps to a file, every page's JSON-LD parses.
Live mode (--live): fetches every sitemap URL plus the hub pages and fails on any
non-200.

Exit code 1 on any failure, so a batch is never called done on a broken link.
"""
import datetime, hashlib, json, pathlib, re, subprocess, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rest  # noqa: E402  خريطة فترات الانتظار: الوقت الكلي = وقت الشغل + الراحة
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda"
fails, warns = [], []

# The gate reads five files from audit/. They are tracked in this repo, because a check that cannot run
# in a clean clone is not a gate: the clone reports every page as unguarded and every hack as unsourced,
# which reads like a content failure and is really a missing input.
INPUTS = {
    "citations.json": "one row per cited page and per hack: the row id and a sha256 of its url",
    "srcqty.json": "each source's ingredient rows",
    "srcserves.json": "each source's servings figure",
    "canonical-aliases.json": "the deliberately merged duplicates",
    "gate-record.json": "the tracked record summarising the private working files",
    "numeric-gaps.json": "the declared list of quantities a live recipe needs and its source does not give",
}


def inputscheck():
    """A missing input is a missing input, not a source failure: say what is missing and stop.

    Without this the content checks run against empty dictionaries and report dozens of pages as
    unguarded and unsourced, which is a wrong answer about the pages instead of the right answer
    about the checkout.
    """
    A = ROOT / "audit"
    missing = [n for n in INPUTS if not (A / n).is_file()]
    if not missing:
        return True
    rec = {}
    try:
        rec = json.loads((A / "gate-record.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    rows = {"citations.json": len(rec.get("sources") or {}) + len(rec.get("hacks") or {}),
            "srcqty.json": len(rec.get("qty") or {}),
            "srcserves.json": len(rec.get("serves") or {})}
    print("gate inputs: %d of %d tracked input file(s) are missing from this checkout:" % (len(missing), len(INPUTS)))
    for n in missing:
        n_rows = rows.get(n)
        print("gate inputs:   audit/%s - %s%s" % (n, INPUTS[n],
              ", %d row(s) in the record" % n_rows if n_rows else ""))
    print("gate inputs: these files are tracked in git - they hold the citations, the source rows and the "
          "servings the gate checks against - so a missing one means the checkout is incomplete, "
          "not that a source is wrong.")
    print("gate inputs: restore them with `git checkout -- audit/` (or clone again). Nothing was checked.")
    return False


def url_sha(url):
    import hashlib
    return hashlib.sha256((url or "").strip().encode("utf-8")).hexdigest()


def _citations():
    """The tracked citation rows: one per cited page and per hack, each with a sha256 of its url.

    The urls themselves are not in this repository. It is public, and a list of where every quantity came
    from is a sourcing plan. A hash proves the row exists and has not changed; the working copy in the
    publishing clone (audit/sources.json, audit/hacks.json) is where a person reads the actual url.
    """
    return (_audit("citations.json", "pages") or {}).get("pages") or {}


def _citation_hacks():
    """The tracked hash rows for the hacks and safety items, same shape as _citations()."""
    return (_audit("citations.json", "pages") or {}).get("hacks") or {}


def citationscheck():
    """Where the working copy of the urls is here, every url must still hash to its tracked row.

    This is what makes the hash worth carrying: a url edited in the working copy without its tracked row
    being updated is a citation that changed under the record, and it fails here rather than passing as
    an unchanged source.
    """
    cited = _citations()
    work = ROOT / "audit" / "sources.json"
    if not work.exists():
        print("citations: %d page(s) carry a tracked source row; the urls are in the publishing clone only, "
              "so they were not re-read here" % len(cited))
        return
    try:
        real = json.loads(work.read_text(encoding="utf-8"))
    except Exception as e:
        fails.append("citations: audit/sources.json does not parse (%s)" % e)
        return
    for pid, url in sorted(real.items()):
        want = cited.get(pid)
        if not want:
            fails.append("citations: %s has a url in the working copy but no tracked citation row - "
                         "run tools/make_gate_record.py and commit audit/" % pid)
        elif url_sha(url) != want:
            fails.append("citations: %s has a different url from its tracked row - the row no longer matches "
                         "the source it was taken from" % pid)
    for pid in sorted(cited):
        if pid not in real:
            fails.append("citations: %s has a tracked citation row but no url in the working copy" % pid)




# a whole word only: «بصل أبيض» must not read as eggs, «ملحمة» must not read as meat
AR = "[\u0621-\u064A]"
ANIMALS = ["لحم", "لحمة", "بسطرمة", "فسيخ", "سمك", "سمكة", "سردين", "بوري", "بلطي", "جمبري",
           "فراخ", "فرخة", "دجاج", "كبدة", "كلاوي", "قوانص", "لبن", "حليب", "جبنة", "زبادي",
           "بيض", "بيضة", "زبدة", "سمنة", "قشطة", "مورتاديلا", "لانشون", "سجق"]
ANIMAL = re.compile(r"(?<!%s)(?:ال)?(?:%s)(?!%s)" % (AR, "|".join(ANIMALS), AR))
PRESERVE = re.compile(r"تمليح|ملّحي|ملحي|ملح خشن|مخلل|تخمير|خمّري|تعليق|علّقي|علّق|تنشيف|نشّفي|تجفيف|جفّفي|تدخين|"
                      r"عتّقي|عتقي|مونة")
ROOMTEMP = re.compile(r"مكان دافي|مكان دافئ|دافي|دافئ|حرارة الغرفة|في الشمس|للشمس|في الهوا|في الهواء|في مكان جاف|"
                      r"مكان مظلم|مكان معتم|برّه التلاجة|بره التلاجة|على الرصيف|في المطبخ")
FRIDGE = re.compile(r"التلاجة|تلاجة|الفريزر|فريزر|التبريد")
LONG = re.compile(r"(?:\d+|[٠-٩]+)(?:\s*لـ\s*(?:\d+|[٠-٩]+))?\s*(يوم|أيام|ايام|أسبوع|اسبوع|أسابيع|اسابيع|شهر|شهور)")
UNIT_DAYS = {"يوم": 1, "أيام": 1, "ايام": 1, "أسبوع": 7, "اسبوع": 7, "أسابيع": 7, "اسابيع": 7, "شهر": 30, "شهور": 30}


def preserve_hits(text):
    """Steps that keep meat, fish or dairy out of the fridge for a day or more.

    Keyed on the instruction, not the dish: the reader is being told to leave an animal protein at
    room temperature long enough for it to be a preservation step rather than a cooking wait.
    """
    out = []
    for piece in re.split(r"(?<=[.!؟])\s+|\n|<li[^>]*>|</li>", text):
        t = re.sub(r"<[^>]+>", " ", piece).strip()
        if len(t) < 12:
            continue
        if not ANIMAL.search(t):
            continue
        if FRIDGE.search(t):
            continue
        m = LONG.search(t)
        if not m:
            continue
        days = int("".join(str("٠١٢٣٤٥٦٧٨٩".index(c)) if c in "٠١٢٣٤٥٦٧٨٩" else c for c in m.group(0).split("لـ")[0].split()[0]))
        days *= UNIT_DAYS[m.group(1)]
        if days < 1:
            continue
        if ROOMTEMP.search(t) or PRESERVE.search(t):
            out.append(t[:160])
    return out


def recipe_body(vis):
    """The text a cook actually reads on a recipe page.

    Header, description, facts, steps, tip and any note inside the recipe content container - but
    not the nav, the chrome, the shopping list, the share row, the ad slot, the ingredient table or
    the related-recipes block, which carry other pages' words or no instructions at all.
    """
    m = re.search(r'<main id="main"[^>]*>(.*)</main>', vis, re.S)
    body = m.group(1) if m else vis
    for pat in (r'<section class="rc-block related">.*?</section>',
                r'<aside class="ad-slot".*?</aside>',
                r'<nav class="recipe-jumps".*?</nav>',
                r'<div class="actions">.*?</div>',
                r'<section class="share-row">.*?</section>',
                r'<ul class="ings">.*?</ul>'):
        body = re.sub(pat, " ", body, flags=re.S)
    return body


def preservecheck():
    """A publish stops when a page instructs preserving meat, fish or dairy outside refrigeration.

    This is a decision gate, not a warning: a page that tells a reader to salt, hang, dry or ferment
    an animal protein somewhere warm for days is the فسيخ and البسطرمة failure, and it must not
    reach the site without a person looking at it. `gate.py --prove-preserve` feeds it one page that
    should trip it and one that should not.
    """
    for page in sorted((ROOT / "r").glob("*/index.html")):
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        body = recipe_body(vis)
        for hit in preserve_hits(body):
            fails.append(f"preserve: {page.parent.name} instructs keeping meat/fish/dairy out of the fridge for days "
                         f"«{hit}» - a person has to decide this page, the publish does not go through")



def recordcheck():
    """The tracked record must match the tracked inputs it summarises.

    audit/gate-record.json is generated from the inputs by tools/make_gate_record.py, and both are
    committed. When the record drifts, every clone checks the old rows and passes pages the inputs
    already changed - which is how 34 checks failed in a clean clone on 12 Dec. Regenerate it with
    tools/make_gate_record.py and commit it in the same change as the input it came from.

    Two fields come from private working files that stay out of the repo (audit-verdicts.json holds the
    working verdicts, derived.json the figures that are ours rather than a source's), and the hack rows
    come from the working hacks.json. Those are only compared where those files exist, which is the
    publishing clone.
    """
    import json as _j
    A = ROOT / "audit"

    def load(name, default=None):
        try:
            return _j.loads((A / name).read_text(encoding="utf-8"))
        except Exception:
            return default

    cit, qty = load("citations.json", {}), load("srcqty.json", {})
    srv = load("srcserves.json", {})
    want = {"sources": {p: True for p in sorted((cit or {}).get("pages") or {})},
            "qty": {p: v for p, v in sorted(qty.items())},
            "serves": {p: v for p, v in sorted(srv.items())}}
    hacks = load("hacks.json")
    if hacks is not None:
        want["hacks"] = sorted(({"id": k, "title": v.get("title", "").strip(), "text": (v.get("text") or "").strip(),
                                 "kind": v.get("kind"), "claim": v.get("claim"),
                                 "sourced": bool((v.get("source") or "").startswith("http"))}
                                for k, v in hacks.items()), key=lambda e: e["title"])
    ver, drv = load("audit-verdicts.json"), load("derived.json")
    if ver is not None:
        # union of the working verdicts and the public withdrawal log: the smaller list alone
        # let 20 withdrawn recipes go unchecked, so the record must summarise both
        want["withdrawn"] = sorted(_withdrawn_ids())
    if drv is not None:
        want["derived"] = sorted(({"page": p, "field": r["field"], "value": r["value"], "basis": r["basis"]}
                                  for p, rows in drv.items() for r in rows), key=lambda e: (e["page"], e["field"]))
    try:
        have = _j.loads((A / "gate-record.json").read_text(encoding="utf-8"))
    except Exception:
        fails.append("record: audit/gate-record.json is unreadable; run tools/make_gate_record.py")
        return
    for key, value in want.items():
        if have.get(key) != value:
            fails.append("record: audit/gate-record.json is stale in «%s» (%d entries on record, %d in the inputs) "
                         "- run tools/make_gate_record.py and commit it with the input it came from"
                         % (key, len(have.get(key) or {}), len(value)))


def prove_preserve():
    """Two fixtures: one that must trip the preservation gate, one that must not."""
    trip = ("سيب اللحمة المملحة معلقة في مكان دافي 10 أيام لحد ما تنشف، وبعدها قطعها.")
    clean = ("سيب الجبنة تحت الكبس 48 لـ 72 ساعة في التلاجة، وغيّر القماش كل 12 ساعة. "
             "وسيب الشوربة تبرد على حرارة الغرفة 10 دقايق قبل ما تحطها التلاجة.")
    desc = ('<main id="main" class="recipe-page"><article class="recipe">'
            '<p class="rabout">الجبنة البلدية بتتقفل وتتساب في مكان دافي 10 أيام بعد التمليح، وبعدها تتقدم.</p>'
            '<ol class="steps"><li>اغسل الإيد وحضّر القماش النضيف.</li></ol></article></main>')
    a, b = preserve_hits(trip), preserve_hits(clean)
    c = preserve_hits(recipe_body(desc))
    print("prove: fixture that should trip            ->", "TRIPS" if a else "did not trip", "|", a[0][:70] if a else "")
    print("prove: fixture that should not             ->", "TRIPS" if b else "does not trip")
    print("prove: hazard in the description, not steps ->", "TRIPS" if c else "did not trip")
    if not a:
        fails.append("preserve proof: the fixture that should trip did not")
    if b:
        fails.append("preserve proof: the clean fixture tripped: %s" % b[0][:80])
    if not c:
        fails.append("preserve proof: a hazard written into the description did not trip")
    return not a or bool(b) or not c


def hackcheck():
    """Every hack on /hiyal/ must carry a ledger entry with a source url behind it.

    The hacks page states numbers a reader acts on (ساعتين، 74 درجة، 3-7 أيام). Unlike a recipe
    page it has no per-item source line, so the ledger is the only record of where each claim
    came from. A hack without an entry, or an entry without a source, is an unsourced number
    on a live page.
    """
    page = ROOT / "hiyal" / "index.html"
    led = ROOT / "audit" / "hacks.json"
    cited = _citation_hacks()
    if not page.exists():
        fails.append("hacks: hiyal/index.html is missing")
        return
    if led.exists():
        try:
            ledger = json.loads(led.read_text(encoding="utf-8"))
        except Exception as e:
            fails.append("hacks: audit/hacks.json does not parse (%s)" % e)
            return
        entries = []
        for hid, v in sorted(ledger.items()):
            url = (v.get("source") or "").strip()
            if not url.startswith("http"):
                fails.append("hacks: «%s» has no source url in the working ledger" % (v.get("title") or hid))
            elif url_sha(url) != cited.get(hid):
                fails.append("hacks: «%s» has a different url from its tracked citation row - "
                             "run tools/make_gate_record.py and commit audit/" % (v.get("title") or hid))
            entries.append({"id": hid, "title": v.get("title", "").strip(), "text": (v.get("text") or "").strip(),
                            "kind": v.get("kind"), "claim": v.get("claim")})
    else:
        entries = [dict(e) for e in (_record().get("hacks") or [])]
        if not entries:
            fails.append("hacks: audit/gate-record.json carries no hack rows and there is no working ledger here")
            return
    for e in entries:
        e["sourced"] = bool(cited.get(e.get("id")))
    h = page.read_text(encoding="utf-8")
    titles = [re.sub(r"<[^>]+>", "", t).strip()
              for t in re.findall(r'<article class="hack-card">.*?<h2>(.*?)</h2>', h, re.S)]
    i = h.find('id="safety"')
    if i > 0:
        seg = h[i:h.find("</section>", i)]
        m = re.search(r"<ul>(.*?)</ul>", seg, re.S)
        if m:
            safety_items = [re.sub(r"<[^>]+>", "", t).strip()
                            for t in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S)]
            titles += safety_items
    by_title = {v["title"].strip(): v for v in entries}
    by_text = {(v.get("text") or "").strip(): v for v in entries}
    for t in titles:
        e = by_title.get(t) or by_text.get(t)
        if not e:
            fails.append("hacks: no ledger entry for «%s»" % t)
            continue
        if not e.get("sourced"):
            fails.append("hacks: «%s» has no source url in the ledger" % t)
        if e.get("kind") not in ("authority", "culinary", "practice"):
            fails.append("hacks: «%s» has no kind (authority/culinary/practice)" % t)
        if e.get("kind") == "practice" and not e.get("claim"):
            fails.append("hacks: «%s» is a practice entry with no recorded basis" % t)
    live = set(titles)
    for e in entries:
        if e["title"].strip() in live:
            continue
        if (e.get("text") or "").strip() and (e.get("text") or "").strip() in live:
            continue
        fails.append("hacks: ledger entry «%s» is not on the page" % e["title"])
    print("hacks: %d on the page, %d in the ledger, %d authority / %d culinary / %d practice"
          % (len(titles), len(entries),
             sum(1 for e in entries if e.get("kind") == "authority"),
             sum(1 for e in entries if e.get("kind") == "culinary"),
             sum(1 for e in entries if e.get("kind") == "practice")))


_REC_CACHE = None


def info_pages():
    """Pages that explain instead of instruct: a url that used to be a recipe, kept live and linked
    but out of the catalogue. A page declares itself with data-kind="info" on <body>; this gate
    then holds it to the opposite rules - no recipe record, no ingredient list, no Recipe data,
    noindex so the recipe sitemap cannot list it - so the marker cannot be used to hide a bad recipe."""
    out = set()
    for p in ROOT.glob("r/*/index.html"):
        if 'data-kind="info"' in p.read_text(encoding="utf-8"):
            out.add(p.parent.name)
    return out


def _html():
    """Every page of the site, never the docs/ publishing mirror."""
    return [q for q in ROOT.rglob("*.html") if "docs" not in q.parts]


_REC_CACHE = None


def _record():
    """The tracked record: the rows the private working files carry, without the urls."""
    global _REC_CACHE
    if _REC_CACHE is None:
        try:
            _REC_CACHE = json.loads((ROOT / "audit" / "gate-record.json").read_text(encoding="utf-8"))
        except Exception:
            _REC_CACHE = {}
    return _REC_CACHE


def _audit(name, key):
    """Read a tracked input. inputscheck() has already proven every one of them is here, so a file
    that will not parse is a broken input and is reported as one, not papered over."""
    p = ROOT / "audit" / name
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        fails.append("inputs: audit/%s does not parse (%s)" % (name, e))
        return {}


def local():
    data = (ROOT / "assets/data.js").read_text(encoding="utf-8")
    ids = re.findall(r'\{"id":"([a-z0-9-]+)"', data)
    # every recipe has a page
    for rid in ids:
        p = ROOT / "r" / rid / "index.html"
        if not p.exists() or p.stat().st_size < 2000:
            fails.append(f"no page for recipe {rid}")
    # an informational page is the inverse of a recipe page, and is held to that
    info = info_pages()
    for pid in sorted(info):
        h = (ROOT / "r" / pid / "index.html").read_text(encoding="utf-8")
        if pid in set(ids):
            fails.append(f"info page {pid} is still a recipe in data.js")
        if '<ul class="ings">' in h:
            fails.append(f"info page {pid} carries an ingredient list")
        if '"@type":"Recipe"' in h:
            fails.append(f"info page {pid} carries Recipe structured data")
        if 'name="robots" content="noindex' not in h:
            fails.append(f"info page {pid} is not noindex, so the sitemap would list it as a recipe")
    # every card link resolves
    for sec in [d.name for d in ROOT.iterdir() if d.is_dir()]:
        idx = ROOT / sec / "index.html"
        if not idx.exists():
            continue
        s = idx.read_text(encoding="utf-8")
        for href in set(re.findall(r'href="(\.\./r/[a-z0-9-]+/index\.html)"', s)):
            target = (ROOT / sec / href).resolve()
            if not target.exists() or target.stat().st_size < 2000:
                fails.append(f"{sec}: card -> missing page {href}")
        for href in set(re.findall(r'href="([a-z0-9-]+/index\.html)"', s)):
            if not (ROOT / sec / href).exists():
                fails.append(f"{sec}: link -> missing {href}")
    # sitemap urls map to files
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    urls = re.findall(r"<loc>([^<]+)</loc>", sm)
    for u in urls:
        rel = u.replace(BASE, "").strip("/")
        p = ROOT / rel / "index.html" if rel else ROOT / "index.html"
        if not p.exists() or p.stat().st_size < 500:
            fails.append(f"sitemap url without a page: {u}")
    # pages present but not in the sitemap
    sm_set = {u.rstrip("/") + "/" for u in urls}
    for d in (ROOT / "r").iterdir():
        u = f"{BASE}/r/{d.name}/"
        if u not in sm_set:
            warns.append(f"page not in sitemap: {u}")
    # ingredient rows must have both a quantity and a name
    for p in list(ROOT.glob("r/*/index.html")):
        if p.parent.name in info:
            continue
        vis = re.sub(r"<script.*?</script>", "", p.read_text(encoding="utf-8"), flags=re.S)
        ul = re.search(r'<ul class="ings">(.*?)</ul>', vis, re.S)
        if not ul:
            fails.append(f"{p.relative_to(ROOT)}: no ingredient list")
            continue
        pairs = []
        for li in re.findall(r"<li[^>]*>(.*?)</li>", ul.group(1), re.S):
            q = re.search(r"<bdi>(.*?)</bdi>", li)
            n = re.search(r'class="ing-n">(.*?)</span>', li)
            qv = q.group(1).strip() if q else ""
            nv = n.group(1).strip() if n else ""
            if not qv or not nv:
                fails.append(f"{p.relative_to(ROOT)}: ingredient row with empty quantity or name ({qv!r}/{nv!r})")
            pairs.append((qv, nv))
        from collections import Counter as _C
        for (qq, nn), c in _C(pairs).items():
            if c > 1:
                fails.append(f"{p.relative_to(ROOT)}: identical ingredient row repeated {c} times ({qq} {nn})")
    # no estimated cost anywhere: the figure was hand-set with no source behind it,
    # so it was removed from every page, card, og image and record. The gate now fails
    # if it comes back in any shape.
    for p in list(ROOT.glob("**/index.html")) + list(ROOT.glob("assets/*.js")):
        txt = p.read_text(encoding="utf-8")
        for bad in ("تكلفة", "💰", "cost-note", "ج تقديرية"):
            if bad in txt:
                fails.append(f"{p.relative_to(ROOT)}: removed cost figure is back ({bad})")
                break
        # جنيه needs a word boundary: عجنيها contains it as letters inside a word
        if re.search(r"(?<![\u0621-\u064A])جنيه(?![\u0621-\u064A])", txt):
            fails.append(f"{p.relative_to(ROOT)}: removed cost figure is back (جنيه)")
    # one dish, one page: no duplicate ids, no duplicate title inside a section
    from collections import Counter
    try:
        raw = (ROOT / "assets/data.js").read_text(encoding="utf-8")
        recipes, _ = json.JSONDecoder().raw_decode(raw[raw.index("["):])
    except Exception as e:
        fails.append(f"data.js does not parse ({str(e)[:60]})")
        recipes = []
    for key, label in ((lambda r: r.get("id"), "id"), (lambda r: (r.get("slug"), r.get("t")), "title in section")):
        for k, c in Counter(key(r) for r in recipes).items():
            if c > 1:
                fails.append(f"duplicate {label}: {k} appears {c} times")
    tsec = Counter(r.get("t") for r in recipes)
    for t, c in tsec.items():
        if c > 1:
            secs = sorted({r.get("slug") for r in recipes if r.get("t") == t})
            if len(secs) > 1:
                warns.append(f"same title in two sections (allowed): {t} {secs}")

    # json-ld must say what the visible page says
    for p in list(ROOT.glob("r/*/index.html")):
        s2 = p.read_text(encoding="utf-8")
        vis = re.sub(r"<script.*?</script>", "", s2, flags=re.S)
        ul = re.search(r'<ul class="ings">(.*?)</ul>', vis, re.S)
        ol = re.search(r'<ol[^>]*steps[^>]*>(.*?)</ol>', vis, re.S)
        if not ul or not ol:
            continue
        body_ings = []
        pairs = []
        for li in re.findall(r"<li[^>]*>(.*?)</li>", ul.group(1), re.S):
            q = re.search(r"<bdi>(.*?)</bdi>", li)
            n = re.search(r'class="ing-n">(.*?)</span>', li)
            sub = re.search(r'class="ing-sub">(.*?)</em>', li)
            if q and n and q.group(1).strip() and n.group(1).strip():
                body_ings.append("%s %s%s" % (q.group(1).strip(), n.group(1).strip(),
                                              " (%s)" % sub.group(1).strip() if sub and sub.group(1).strip() else ""))
        body_steps = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip()
                      for x in re.findall(r"<li[^>]*>(.*?)</li>", ol.group(1), re.S)]
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s2, re.S):
            try:
                d = json.loads(m.group(1))
            except Exception:
                continue
            for n in d.get("@graph", [d]):
                if n.get("@type") != "Recipe":
                    continue
                if n.get("recipeIngredient") != body_ings:
                    fails.append(f"{p.parent.name}: json-ld ingredients differ from the page "
                                 f"({len(n.get('recipeIngredient', []))} vs {len(body_ings)})")
                ld_steps = [x.get("text") if isinstance(x, dict) else str(x)
                            for x in n.get("recipeInstructions", [])]
                if ld_steps != body_steps:
                    fails.append(f"{p.parent.name}: json-ld steps differ from the page "
                                 f"({len(ld_steps)} vs {len(body_steps)})")
    # stated ingredient count must equal the number of ingredient rows, everywhere it is stated
    for p in list(ROOT.glob("r/*/index.html")):
        s3 = p.read_text(encoding="utf-8")
        vis = re.sub(r"<script.*?</script>", "", s3, flags=re.S)
        u = re.search(r'<ul class="ings">(.*?)</ul>', vis, re.S)
        if not u:
            continue
        chunks = [c for c in re.split(r"<li[^>]*>", u.group(1)) if c.strip()]
        # RULE (settled 11 Dec, parent): the stated ingredient count is every row the reader can
        # see, a «حسب الرغبة» row included. Chip, lead, meta, og and JSON-LD all equal this number.
        rows = len(chunks)
        if rows == 0:
            fails.append(f"{p.parent.name}: ingredient list has no rows")
        fact = re.search(r"<b><bdi>(\d+)</bdi></b><span>(?:مكوّن|مكوّنات)</span>", vis)
        if fact and int(fact.group(1)) != rows:
            fails.append(f"{p.parent.name}: facts say {fact.group(1)} ingredients, page has {rows} rows")
        lead = re.search(r'<p class="rlead">.*?(\d+)\s*مكوّن', vis, re.S)
        if lead and int(lead.group(1)) != rows:
            fails.append(f"{p.parent.name}: lead line says {lead.group(1)} ingredients, page has {rows} rows")
        for m in re.finditer(r'<meta[^>]+content="([^"]*)"', s3):
            c = m.group(1)
            n = re.search(r"(\d+)\s*مكوّن", c)
            if n and int(n.group(1)) != rows:
                fails.append(f"{p.parent.name}: meta description says {n.group(1)} ingredients, page has {rows} rows")
    # data.js ingredient lists must match the page rows
    for r in recipes:
        p = ROOT / "r" / str(r.get("id")) / "index.html"
        if not p.exists():
            continue
        vis = re.sub(r"<script.*?</script>", "", p.read_text(encoding="utf-8"), flags=re.S)
        u = re.search(r'<ul class="ings">(.*?)</ul>', vis, re.S)
        if not u:
            continue
        chunks = [c for c in re.split(r"<li[^>]*>", u.group(1)) if c.strip()]
        rows = len(chunks)
        if len(r.get("ings") or []) != rows:
            fails.append(f"{r.get('id')}: data.js lists {len(r.get('ings') or [])} ingredients, page has {rows} rows")

    # أي صفحة بتطبخ دواجن — بما فيها كبد وقوانص الفراخ والحمام — لازم تقول درجة الحرارة الداخلية
    # 74 مئوية (165 فهرنهايت) في نصها الظاهر. الغياب فشل، مش بس الرقم الغلط.
    _poultry = re.compile(r"دجاج|فراخ|ديك رومي|قوانص|كبد فراخ|كبدة فراخ|"
                          r"حمام(?!\s*م(?:يّة|ية|اء))|بط(?:ة|تين|تان)")  # حمام ميّة = water bath, مش طير
    # مرقة أو مكعب مرقة أو شوربة فراخ/دجاج توابل، مش دواجن بتتطبخ: مفيش معيار حرارة على مكعب
    # مرقة. الاستثناء محصور في التركيبات دي بالظبط، فـ«فراخ» لوحدها تفضل في النطاق
    _stock = re.compile(r"(?:مكعب(?:ين|ات)?\s+)?(?:مرقة|مرق|شوربة)\s+(?:فراخ|دجاج)(?:\s+فوري(?:ة)?)?")
    for p3 in sorted(ROOT.glob("r/*/index.html")):
        t3 = p3.read_text(encoding="utf-8")
        v3 = re.sub(r"<script.*?</script>", "", t3, flags=re.S)
        ul3 = re.search(r'<ul class="ings">(.*?)</ul>', v3, re.S)
        ol3 = re.search(r'<ol[^>]*steps[^>]*>(.*?)</ol>', v3, re.S)
        if not ul3 or not ol3:
            continue
        names = [_stock.sub(" ", re.sub(r"<[^>]+>", " ", x)) for x in re.findall(r"<li[^>]*>(.*?)</li>", ul3.group(1), re.S)]
        steps3 = [_stock.sub(" ", re.sub(r"<[^>]+>", " ", x)) for x in re.findall(r"<li[^>]*>(.*?)</li>", ol3.group(1), re.S)]
        if not any(_poultry.search(x) for x in names) or not any(_poultry.search(x) for x in steps3):
            continue
        if not re.search(r"74\s*(?:°|درجة)", v3):
            fails.append(f"{p3.parent.name}: cooks poultry but never states the 74C internal temperature")

    # كبدة البقر والجاموس (وكبد وقوانص الفراخ) مش معيار واحد: لحوم الأعضاء البقرية 160 فهرنهايت =
    # 71 مئوية، والدواجن 165 فهرنهايت = 74. الصفحة اللي بتطبخ كبدة بقرية لازم تقول 71، وممنوع
    # تقول 74 معاها — رقمين في صفحة واحدة تناقض، مش احتياط. المصدر: USDA FSIS «Beef from Farm to
    # Table» — «Cook all organ and variety meats (such as heart, kidney, liver and tongue) to 160 F».
    _liver = re.compile(r"كبدة|كبد|كلاوي")
    for p4 in sorted(ROOT.glob("r/*/index.html")):
        t4 = p4.read_text(encoding="utf-8")
        t4 = re.sub(r'<h2>جرّبي كمان</h2>.*?</section>', '', t4, flags=re.S)  # neighbours are other pages
        v4 = re.sub(r"<script.*?</script>", "", t4, flags=re.S)
        ul4 = re.search(r'<ul class="ings">(.*?)</ul>', v4, re.S)
        ol4 = re.search(r'<ol[^>]*steps[^>]*>(.*?)</ol>', v4, re.S)
        if not ul4 or not ol4:
            continue
        # مرق الدجاج أو اللحم مكوّن سايل، مش بروتين الصفحة: صفوف المرق بتتشال قبل ما نقرر
        # الصفحة دي كبدة بقرية ولا دواجن.
        rows4 = [x for x in re.findall(r"<li[^>]*>(.*?)</li>", ul4.group(1), re.S)
                 if "مرق" not in re.sub(r"<[^>]+>", " ", x)]
        names4 = " ".join(re.sub(r"<[^>]+>", " ", x) for x in rows4)
        if not _liver.search(names4) or _poultry.search(names4):
            continue
        if not re.search(r"71\s*(?:°|درجة)", v4):
            fails.append(f"{p4.parent.name}: cooks bovine liver/offal but never states the 71C (160F) organ-meat criterion")
        if re.search(r"74\s*(?:°|درجة)", v4):
            fails.append(f"{p4.parent.name}: bovine liver/offal page states 74C, the poultry figure; organ meat is 71C (160F)")

    # poultry offal must carry 74C, never 71C
    offal = re.compile(r"قوانص|كبدة فراخ|كبد فراخ|قلب فراخ")
    for p2 in sorted(ROOT.glob("r/*/index.html")):
        t = p2.read_text(encoding="utf-8")
        t = re.sub(r'<h2>جرّبي كمان</h2>.*?</section>', '', t, flags=re.S)  # neighbours are other pages' content
        if not offal.search(t):
            continue
        if re.search(r"71\s*(?:°|درجة)", t):
            fails.append(f"{p2.parent.name}: poultry offal page states 71C, must be 74C")
        if not re.search(r"74\s*(?:°|درجة)", t):
            fails.append(f"{p2.parent.name}: poultry offal page does not state 74C")

    # اللحمة المفرومة ليها رقمها: 71 مئوية (160 فهرنهايت) للحمة البقر أو الضاني المفرومة،
    # و74 للفراخ المفرومة. الغياب فشل مش بس الرقم الغلط. الرقم لازم يبقى في النص الظاهر
    # (مش في JSON-LD ولا في الشيبس)، وبيتقبل بالصيغ اللي بنكتب بيها فعلاً: 71°م، 71 مئوية، ٧١°م.
    _mince_mark = re.compile(r"مفروم|مفرمة|كفتة|سجق|برجر|بفتيك")
    _red_meat = re.compile(r"لحم|لحمة|ضاني|ضأن|بقر|بقري|عجل|جاموس")
    _bird_meat = re.compile(r"فراخ|دجاج|ديك رومي|بط(?:ة|تين|تان)")
    _c71 = re.compile(r"(?<![\d٠-٩])[٧7][١1]\s*(?:°|درجة)")
    _c74 = re.compile(r"(?<![\d٠-٩])[٧7][٤4]\s*(?:°|درجة)")
    for p6 in sorted(ROOT.glob("r/*/index.html")):
        t6 = p6.read_text(encoding="utf-8")
        t6 = re.sub(r'<h2>جرّبي كمان</h2>.*?</section>', '', t6, flags=re.S)  # neighbours are other pages
        v6 = re.sub(r"<script.*?</script>", "", t6, flags=re.S)
        ul6 = re.search(r'<ul class="ings">(.*?)</ul>', v6, re.S)
        if not ul6:
            continue
        # مرق مكوّن سايل مش بروتين الصفحة، و«بقدونس مفروم» مش لحمة مفرومة: الشرط إن كلمة
        # التفرير وكلمة النوع يبقوا في نفس صف المكوّن
        rows6 = [re.sub(r"<[^>]+>", " ", x) for x in re.findall(r"<li[^>]*>(.*?)</li>", ul6.group(1), re.S)]
        rows6 = [x for x in rows6 if "مرق" not in x]
        red_mince = (any(_mince_mark.search(x) and _red_meat.search(x) for x in rows6)
                     or any(re.fullmatch(r"\s*كفتة\s*", x) for x in rows6))
        bird_mince = any(_mince_mark.search(x) and _bird_meat.search(x) for x in rows6)
        if red_mince and not _c71.search(v6):
            _ex = _excused(p6.parent.name, "mince", "71")
            if _ex:
                warns.append(f"exception: {p6.parent.name} «mince 71» - {_ex}")
            else:
                fails.append(f"{p6.parent.name}: minced red meat but never states the 71C (160F) internal temperature")
        if bird_mince and not _c74.search(v6):
            _ex = _excused(p6.parent.name, "mince", "74")
            if _ex:
                warns.append(f"exception: {p6.parent.name} «mince 74» - {_ex}")
            else:
                fails.append(f"{p6.parent.name}: minced poultry but never states the 74C (165F) internal temperature")

    # an edit that matched nothing must block the publish
    guard = pathlib.Path("/tmp/edit-guard.json")
    if guard.exists():
        try:
            g = json.loads(guard.read_text(encoding="utf-8"))
        except Exception:
            g = {"unmatched": ["unreadable guard file"]}
        if g.get("unmatched"):
            fails.append(f"edit guard: {len(g['unmatched'])} edit(s) matched nothing: {g['unmatched'][:3]}")

    # json-ld sanity
    for p in list(ROOT.glob("r/*/index.html")):
        s = p.read_text(encoding="utf-8")
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try:
                d = json.loads(m.group(1))
            except Exception as e:
                fails.append(f"{p.relative_to(ROOT)}: bad json-ld ({str(e)[:60]})")
                continue
            for n in d.get("@graph", [d]):
                if n.get("@type") == "Recipe":
                    if len(n.get("recipeIngredient", [])) < 2:
                        fails.append(f"{p.relative_to(ROOT)}: <2 ingredients in json-ld")
                    if not n.get("recipeInstructions"):
                        fails.append(f"{p.relative_to(ROOT)}: no steps in json-ld")
    return len(urls), len(ids)


def fetch(u):
    req = urllib.request.Request(u, headers={"User-Agent": "gate/1.0", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return u, r.status
    except urllib.error.HTTPError as e:
        return u, e.code
    except Exception as e:
        return u, str(e)[:40]


def live():
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    urls = re.findall(r"<loc>([^<]+)</loc>", sm)
    urls += [BASE + "/", BASE + "/search/"]
    urls = sorted(set(urls))
    with ThreadPoolExecutor(max_workers=12) as ex:
        for u, st in ex.map(fetch, urls):
            if st != 200:
                fails.append(f"live {st}: {u}")
    return len(urls)



BAD_TOKENS = [("خضرا", r"خضرا(?!ء)"), ("توم", r"(?<![\u0621-\u064A])توم(?![\u0621-\u064A])")]


def ortho():
    """Spellings we have already corrected once must not come back."""
    for page in sorted((ROOT / "r").glob("*/index.html")):
        body = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        for name, pat in BAD_TOKENS:
            m = re.findall(pat, body)
            if m:
                fails.append(f"spelling {name} x{len(m)}: {page.parent.name}")



def metacheck():
    """The description tags must carry the same time, servings and row count the page shows."""
    import sys as _s
    _s.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import meta as _m
    for page in sorted((ROOT / "r").glob("*/index.html")):
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        # القاعدة نفسها اللي meta.py بيولد بيها، فالفحص بيقارن الصفحة بالمطلوب مش بأرقام في نص
        if _m.fix(page) == 'changed':
            fails.append(f"{page.parent.name}: description tags out of date (meta/og/twitter/ld)")


# جرد صريح للي الموقع بيقدّمه فعلاً، ملف بنوع: صفحات HTML، وصور، وأصول، وبيانات الصفحات
# (data.js وcatalog.js امتدادهم .js)، وrobots وsitemap و.nojekyll. أي حاجة تانية بتفشل
# مهما كان اسمها أو امتدادها، لأن كل اللي في مجلد النشر بيتقدّم للعامة بلا فلتر.
SERVED_HTML_EXT = {".html"}
SERVED_ASSET_EXT = {".css", ".js", ".jpg", ".jpeg", ".webp", ".png", ".svg", ".ico",
                    ".woff", ".woff2"}
SERVED_EXACT = {"robots.txt", "sitemap.xml", ".nojekyll", ".gitignore"}


def servedtreecheck():
    """كل ملف في مجلد النشر بيتقدّم للزائر، فالجرد لازم يكون بالاسم مش بالنوع.

    الفحص بيمشي على ملفات git المتتبَّعة، وبعدها على مجلد النشر نفسه كما هو وقت النشر
    (بما فيه أي ملف مولَّد أو غير متتبَّع). المسموح: صفحات HTML، وأصول بامتدادات معروفة،
    وثلاثة ملفات بأسمائها. غير كده بيفشل، عشان ملف شغل زي notes.txt أو proof.json ما يعدّيش.
    """
    # مجلد النشر هو اللي بيتقدّم. ملفات الأدوات والـspecs بره docs مش منشورة (اتأكدنا
    # إن /tools/ و/specs/ بيرجعوا 404)، فالجرد بيتحكم في docs/ بالاسم.
    tracked = [r for r in subprocess.run(["git", "-C", str(ROOT), "ls-files"],
                                         capture_output=True, text=True).stdout.split()
               if r.startswith("docs/")]
    served = [(r[len("docs/"):], r) for r in tracked]
    for rel in subprocess.run(["git", "-C", str(ROOT), "ls-files"],
                              capture_output=True, text=True).stdout.split():
        if "/" not in rel and rel.startswith(".") and rel not in SERVED_EXACT:
            fails.append("served tree: %s is a dotfile at the repo root" % rel)
    pub = ROOT / "docs"
    if pub.exists():
        for f in sorted(pub.rglob("*")):
            if f.is_file():
                rel = f.relative_to(pub).as_posix()
                if rel not in tracked:
                    served.append((rel, "docs/" + rel))
    for rel, where in served:
        if rel in SERVED_EXACT or rel.rsplit("/", 1)[-1] in SERVED_EXACT:
            continue
        ext = ("." + rel.rsplit(".", 1)[-1].lower()) if "." in rel.rsplit("/", 1)[-1] else ""
        if ext in SERVED_HTML_EXT or ext in SERVED_ASSET_EXT:
            continue
        fails.append("served tree: %s (%s) is not in the inventory of what the site serves"
                     % (rel, where))


def cardtimecheck():
    """الكارت لازم يقول اللي الصفحة بتقوله: الوقت، ووقت الانتظار كمان.

    الصفحة هي الحقيقة: شيب الوقت وسطر الانتظار. data.js وcatalog.js لازم يطابقوهم،
    وإلا الكارت بيوعد القارئ بحاجة والصفحة بتقول حاجة تانية. الفحص بيشغّل
    tools/cardtime.py --check، وبعده الـselftest اللي بيزرع عيبين ويتأكد إن الفحص بيمسكهم،
    عشان الفحص نفسه ما يبقاش بيعدّي على الفاضي.
    """
    for args, label in ((["--check"], "parity"), (["--selftest"], "selftest")):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "cardtime.py")] + args,
                           capture_output=True, text=True)
        if r.returncode == 0:
            continue
        out = (r.stdout or "") + (r.stderr or "")
        if label == "parity":
            for line in out.splitlines():
                if line.startswith("FAIL: "):
                    fails.append("cardtime: " + line[6:])
            if not any(line.startswith("FAIL: ") for line in out.splitlines()):
                fails.append("cardtime: the parity check itself failed: " + out.strip()[-300:])
        else:
            fails.append("cardtime: the check's own selftest did not pass, so a pass means nothing: "
                         + out.strip()[-300:])


def yieldcheck():
    """recipeYield is what the page renders as the ingredients heading: it must equal the serves chip."""
    AR = "٠١٢٣٤٥٦٧٨٩"
    for page in sorted((ROOT / "r").glob("*/index.html")):
        raw = page.read_text(encoding="utf-8")
        vis = re.sub(r"<script.*?</script>", "", raw, flags=re.S)
        PEOPLE = ("أفراد", "فرد", "فردين")
        chip = re.search(r"<bdi>([٠-٩0-9]+)</bdi></b><span>(أفراد|فرد|فردين)</span>", vis)
        if chip:
            unit = chip.group(2)
        else:
            # a source that states its yield in pieces («20 قطعة», «12-14 فطيرة») keeps that wording
            chip = re.search(r"<bdi>([٠-٩0-9–—-]+)</bdi></b><span>(?!(?:دقيقة|مكوّن))([^<]{2,12})</span>", vis)
            unit = chip.group(2) if chip else None
        y = re.search(r'"recipeYield":"?([^",}]*)"?', raw)
        if not chip or not y:
            continue
        num = "".join(str(AR.index(c)) if c in AR else c for c in chip.group(1))
        want = num if unit in PEOPLE else "%s %s" % (num, unit)
        if y.group(1).strip() != want:
            fails.append(f"{page.parent.name}: recipeYield {y.group(1)} but the serves chip says {want}")
        # المثنى «فردين» بيقول اتنين، فالعنوان بيبقى «(فردين)» من غير رقم.
        # الاستثناء ضيق عن قصد: الوحدة مثنى والرقم ٢ بس — أي عدد تاني بيفضل رقم + الوحدة.
        want_head = unit if (unit == "فردين" and num == "2") else num + " " + unit
        head = re.search(r"<h2>المقادير <small>\(([^)]+)\)</small></h2>", vis)
        if head:
            got = "".join(str(AR.index(c)) if c in AR else c for c in head.group(1)).strip()
            if got != want_head:
                fails.append(f"{page.parent.name}: ingredients heading says «{got}», serves chip says «{want_head}»")



def hubcheck():
    """One page, one hub: no page listed in two sections, and the cards must add up to data.js."""
    SECS = ["masry", "helw", "snacks", "italy", "faransi", "lubnani", "iraqi", "turath", "saudi", "saudi-helw", "emirati"]
    seen = {}
    total = 0
    for sec in SECS:
        p = ROOT / sec / "index.html"
        if not p.exists():
            continue
        vis = re.sub(r"<script.*?</script>", "", p.read_text(encoding="utf-8"), flags=re.S)
        cards = re.findall(r'<a class="rcard" href="\.\./r/([a-z0-9-]+)/(?:index\.html)?"', vis)
        total += len(cards)
        for c in cards:
            seen.setdefault(c, []).append(sec)
    for c, secs in seen.items():
        if len(secs) > 1:
            fails.append(f"hub duplicate: {c} listed in {' and '.join(secs)}")
    try:
        raw = (ROOT / "assets/data.js").read_text(encoding="utf-8")
        recs, _ = json.JSONDecoder().raw_decode(raw[raw.index("["):])
    except Exception:
        return
    if total != len(recs):
        fails.append(f"hub cards {total} vs {len(recs)} recipes in data.js")



def guardintegrity():
    """Blocked is not guarded: a page only counts if its source rows and servings really exist."""
    try:
        import json as _j
        src = _citations()
        q = _audit('srcqty.json', 'qty')
        sv = _audit('srcserves.json', 'serves')
    except Exception:
        return
    for pid in sorted(set(src) & set(q) & set(sv)):
        rows = (q.get(pid) or {}).get('rows') or []
        if not rows:
            fails.append(f"guard: {pid} counts as guarded with no source rows")
        for r in rows:
            if not str(r.get('src', '')).strip():
                fails.append(f"guard: {pid} row «{r.get('key')}» has no source figure")
        if sv.get(pid) in (None, '', {}, 0):
            fails.append(f"guard: {pid} counts as guarded with no servings figure")


def tagmapcheck():
    """Every ingredient tag a recipe uses must be selectable in the picker, and mapped only once.

    A tag outside the picker can never be matched, so its recipe can never reach a full match and the
    missing-ingredient label falls back to raw English. tools/normalize_tags.py writes the mapping;
    this fails the publish if any tag slips through.
    """
    STAPLES = {"salt", "oil", "water", "ice"}
    try:
        raw = (ROOT / "assets/data.js").read_text(encoding="utf-8")
        recs, _ = json.JSONDecoder().raw_decode(raw[raw.index("[", raw.index("window.RECIPES")):])
        pantry, _ = json.JSONDecoder().raw_decode(raw[raw.index("[", raw.index("window.PANTRY")):])
    except Exception as e:
        fails.append("tags: data.js is unreadable (%s)" % str(e)[:60])
        return
    selectable, dupes = set(), []
    for p in pantry:
        for t in p.get("tags") or []:
            if t in selectable:
                dupes.append(t)
            selectable.add(t)
    for t in sorted(set(dupes)):
        fails.append("tags: %s is offered by more than one picker entry" % t)
    unmapped = {}
    for r in recs:
        for t in r.get("ingTags") or []:
            if t not in selectable and t not in STAPLES:
                unmapped.setdefault(t, []).append(r["id"])
    for t, ids in sorted(unmapped.items()):
        fails.append("tags: %s is used by %d recipe(s) but is not selectable (%s)"
                     % (t, len(ids), ids[0]))


def datacheck():
    """data.js is the single source: the time, people and cost a page shows must be its record's."""
    try:
        raw = (ROOT / "assets/data.js").read_text(encoding="utf-8")
        recs, _ = json.JSONDecoder().raw_decode(raw[raw.index("["):])
    except Exception:
        return
    AR = "٠١٢٣٤٥٦٧٨٩"
    for r in recs:
        if "cost" in r:
            fails.append(f"{r['id']}: data.js still carries a cost figure")
        page = ROOT / "r" / r["id"] / "index.html"
        if not page.exists():
            continue
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        for key, pat, label in (
            ("time", r'<bdi>([٠-٩0-9]+)</bdi></b><span>دقيقة</span>', "time"),
            ("serves", r'<bdi>([٠-٩0-9]+)</bdi></b><span>(?:أفراد|فرد|فردين)</span>', "serves"),
        ):
            m = re.search(pat, vis)
            if not m:
                continue
            want = r.get(key)
            got = "".join(str(AR.index(c)) if c in AR else c for c in m.group(1))
            if want is not None and str(want) != str(got):
                fails.append(f"{r['id']}: {label} chip says {got}, data.js says {want}")



def numeralcheck():
    """3 to 10 takes a plural counted noun; 1 and 2 keep the singular, 11 and up the singular accusative."""
    AR = "٠١٢٣٤٥٦٧٨٩"
    SING = {"كوب", "فص", "ثمرة", "حبة", "ملعقة", "كأس", "رأس", "حزمة", "ورقة", "بيضة", "بصلة"}
    COLLECTIVE = {"صفار", "سمان", "بيض"}
    for page in sorted((ROOT / "r").glob("*/index.html")):
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        for q, n in re.findall(r'class="ing-q"><bdi>(.*?)</bdi></span> <span class="ing-n">(.*?)</span>', vis):
            qq = "".join(str(AR.index(c)) if c in AR else c for c in q).strip()
            m = re.match(r"(\d+)\s*(.*)$", qq)
            if not m:
                continue
            v = int(m.group(1))
            if not (3 <= v <= 10):
                continue
            rest = m.group(2).strip()
            first = rest.split()[0] if rest else (n.split()[0] if n.split() else "")
            if first in COLLECTIVE:
                continue
            if first in SING:
                fails.append(f"{page.parent.name}: {v} with a singular «{first}» ({q} {n})")



AR_DIG = "٠١٢٣٤٥٦٧٨٩"
WORDS = {"نص": 0.5, "نصف": 0.5, "ربع": 0.25, "تلات أرباع": 0.75, "ثلاثة أرباع": 0.75, "كوب إلا ربع": 0.75}
UNITS = [("كوب إلا ربع", 1, "كوب"), ("ملاعق كبيرة", 1, "ملعقة كبيرة"), ("ملاعق صغيرة", 1, "ملعقة صغيرة"),
         ("ملعقة كبيرة", 1, "ملعقة كبيرة"), ("ملعقة صغيرة", 1, "ملعقة صغيرة"),
         ("كيلو", 1, "كيلو"), ("كجم", 1, "كيلو"), ("جرام", 1, "جم"), ("جم", 1, "جم"),
         ("لتر", 1, "لتر"), ("مل", 1, "مل"), ("أكواب", 1, "كوب"), ("كوب", 1, "كوب"),
         ("حبات", 1, "حبة"), ("حبة", 1, "حبة"), ("بصلات", 1, "بصلة"), ("بصلة", 1, "بصلة"),
         ("فصوص", 1, "فص"), ("فص", 1, "فص"), ("مثلث", 1, "مثلث"), ("حزمة", 1, "حزمة"), ("رأس", 1, "رأس")]
QBASE = {"كيلو": ("g", 1000), "جم": ("g", 1), "لتر": ("ml", 1000), "مل": ("ml", 1),
        "كوب": ("ml", 240), "ملعقة كبيرة": ("ml", 15), "ملعقة صغيرة": ("ml", 5),
        "حبة": ("n", 1), "بصلة": ("n", 1), "فص": ("n", 1), "مثلث": ("n", 1), "حزمة": ("n", 1), "رأس": ("n", 1)}


def dig(s):
    return "".join(str(AR_DIG.index(c)) if c in AR_DIG else c for c in s)


def qparse(text):
    """quantity string -> (base unit family, amount) or None."""
    t = text.strip()
    t = "".join(str(AR_DIG.index(c)) if c in AR_DIG else c for c in t)
    if "حسب" in t or "رشة" in t or "قطعة" in t:
        return None
    if t in ("كوب", "أكواب"):
        return ("ml", 240)
    for u, _, canon in UNITS:
        if t == u:
            fam, mult = QBASE[canon]
            return (fam, mult)
    for word in ("كوب إلا ربع", "تلات أرباع", "ثلاثة أرباع", "نصف", "نص", "ربع"):
        if t.startswith(word):
            rest = t[len(word):].strip()
            num = WORDS[word]
            if word == "كوب إلا ربع" and not rest:
                return ("ml", num * 240)
            for u, _, canon in UNITS:
                if rest.startswith(u):
                    fam, mult = QBASE[canon]
                    return (fam, num * mult)
            return None
    m = re.match(r"(\d+(?:\.\d+)?)\s*(.*)$", t)
    if not m:
        return None
    num = float(m.group(1)); rest = m.group(2).strip()
    for u, _, canon in UNITS:
        if rest.startswith(u):
            fam, mult = QBASE[canon]
            return (fam, num * mult)
    if not rest:
        return ("n", num)
    return None


_EXC = None


def _excused(page, check, key):
    """استثناء مسجّل في audit/check-exceptions.json (بصفحته ومفتاحه وسببه وتاريخه وكوميته)."""
    global _EXC
    if _EXC is None:
        try:
            import json as _j
            _EXC = _j.loads((ROOT / "audit" / "check-exceptions.json").read_text(encoding="utf-8")).get("exceptions") or []
        except Exception:
            _EXC = []
    for e in _EXC:
        if e.get("page") == page and e.get("check") == check and e.get("key") == key:
            return "%s (استثناء مسجّل %s، كوميت %s)" % (e.get("reason", ""), e.get("date", ""), e.get("commit", ""))
    return None


def _withdrawn_ids():
    """الصفحات اللي اتشالت من الكتالوج بسبب مسجّل في audit/withdrawn.json (أو الليدجر القديم)."""
    import json as _j
    ids = set()
    for name in ("withdrawn.json", "audit-verdicts.json"):
        try:
            d = _j.loads((ROOT / "audit" / name).read_text(encoding="utf-8"))
        except Exception:
            continue
        if name == "withdrawn.json":
            ids |= {e.get("page") for e in d.get("entries", [])}
        else:
            ids |= {k for k, v in d.items() if isinstance(v, str) and "taken down" in v}
    return {i for i in ids if i}


def ratiocheck():
    """A page scaled from a source must carry one scale factor across its rows."""
    import json as _json
    spec = _audit("srcqty.json", "qty")
    if not spec:
        warns.append("srcqty: no source rows logged, the ratio check is not checking anything")
        return
    gone = _withdrawn_ids()
    for slug, entry in spec.items():
        if slug in gone:
            continue
        page = ROOT / "r" / slug / "index.html"
        if not page.exists():
            fails.append(f"{slug}: srcqty entry but no page")
            continue
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        rows = re.findall(r'class="ing-q"><bdi>(.*?)</bdi></span> <span class="ing-n">(.*?)</span>', vis)
        ours = [(" ".join(re.sub(r"<[^>]+>", "", q).split()), " ".join(re.sub(r"<[^>]+>", "", n).split())) for q, n in rows]
        ratios = []
        for r in entry["rows"]:
            # digits are compared in ASCII on both sides: fix_numerals.py rewrites the page to ASCII,
            # so a source row written in Arabic-Indic digits must still match its ingredient
            hit = next(((q, n) for q, n in ours if dig(r["key"]) in dig(n)), None)
            if not hit:
                if _excused(slug, "srcqty", r["key"]):
                    warns.append(f"exception: {slug} «{r['key']}» - {_excused(slug, 'srcqty', r['key'])}")
                else:
                    fails.append(f"{slug}: source row «{r['key']}» has no ingredient on the page")
                continue
            a = qparse(hit[0]); b = qparse(r["src"])
            if not a or not b or a[0] != b[0]:
                continue
            ratios.append((r["key"], a[1] / b[1]))
        if len(ratios) < 2:
            continue
        lo = min(x[1] for x in ratios); hi = max(x[1] for x in ratios)
        if hi > lo * 1.25:
            if _excused(slug, "srcqty", "*"):
                warns.append(f"exception: {slug} «نسب الصفوف» - {_excused(slug, 'srcqty', '*')}")
                continue
            fails.append(f"{slug}: rows scale differently from the source " +
                         ", ".join(f"{k}={v:.2f}" for k, v in ratios))



def liquidcheck():
    """A step that measures a liquid the ingredient list does not carry is a hole in the recipe."""
    NUMS = r"(?:\d+(?:[.,]\d+)?|[٠-٩]+|نص|نصف|ربع|تلات أرباع|كوب إلا ربع)"
    UNITS = r"(?:أكواب|كوب|مل|لتر|ملاعق كبيرة|ملعقة كبيرة|ملاعق صغيرة|ملعقة صغيرة)"
    LIQ = r"(مية|ماء|ميّة|مرقة|مرق|شوربة|شوربه|لبن|حليب|كريمة)"
    pat = re.compile(NUMS + r"\s*" + UNITS + r"\s*(?:من\s+)?" + LIQ)
    for page in sorted((ROOT / "r").glob("*/index.html")):
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        u = re.search(r'<ul class="ings">(.*?)</ul>', vis, re.S)
        o = re.search(r'<ol class="steps">(.*?)</ol>', vis, re.S)
        if not u or not o:
            continue
        ings = re.sub(r"<[^>]+>", " ", u.group(1))
        steps = re.sub(r"<[^>]+>", " ", o.group(1))
        for m in pat.finditer(steps):
            liq = m.group(1)
            key = {"ماء": "مية|ميّة|ميه|ماء", "ميّة": "مية|ميّة|ميه|ماء", "مية": "مية|ميّة|ميه|ماء", "مرق": "مرقة|مرق",
                   "شوربه": "شوربة|شوربه", "حليب": "لبن|حليب"}.get(liq, liq)
            if not re.search(key, ings):
                fails.append(f"{page.parent.name}: a step measures «{m.group(0)}» but the ingredient list has no {liq}")

def stepqtycheck():
    """A step may use part of an ingredient row, but never more than the row holds.
    A step that asks for a bigger measure than its own ingredient list gives is the
    nagets failure: the row says two tablespoons of milk and the step says a cup."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from stepqty import hits
    for page in sorted((ROOT / "r").glob("*/index.html")):
        s = page.read_text(encoding="utf-8")
        vis = re.sub(r"<script.*?</script>", "", s, flags=re.S)
        for (i, q, name, rowq, why) in hits(vis):
            fails.append(f"{page.parent.name}: step {i} asks «{q} {name}» but the row gives «{rowq}» ({why})")

def fitcheck():
    """A filling has to fit inside what it stuffs."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from fitcheck import check, FAMILY, LIMIT
    for page in sorted((ROOT / "r").glob("*/index.html")):
        s = page.read_text(encoding="utf-8")
        vis = re.sub(r"<script.*?</script>", "", s, flags=re.S)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", vis, re.S)
        if not (FAMILY.search(page.parent.name) or (h1 and "محشي" in h1.group(1))):
            continue
        r = check(vis)
        if r and r[4] > LIMIT:
            fails.append(f"{page.parent.name}: filling is {r[4]:.2f}x the capacity of what it stuffs ({r[2]:.0f} جم filling vs {r[3]:.0f} جم capacity)")


def withdrawncheck():
    """A page the ledger records as taken down must be gone everywhere: no folder,
    no data.js entry, no sitemap url, no card, no internal link - and no spec carrying its method."""
    import json as _j
    gone = _withdrawn_ids()
    # the build input is public too: a spec or quantity file for a withdrawn recipe may only be a
    # withdrawal note. Steps, ingredients, quantities, a tip or a blurb mean the method is still there.
    for pid in gone:
        for name in ("spec_%s.json" % pid, "qty_%s.json" % pid):
            f = ROOT / "specs" / name
            if not f.exists():
                continue
            try:
                d = _j.loads(f.read_text(encoding="utf-8"))
            except Exception as e:
                fails.append("withdrawn spec: specs/%s does not parse (%s)" % (name, e))
                continue
            rec = d[0] if isinstance(d, list) and d else d
            if not isinstance(rec, dict):
                fails.append("withdrawn spec: specs/%s is not a note" % name)
                continue
            carries = [k for k in ("steps", "ings", "tip", "about") if rec.get(k)]
            if carries:
                fails.append("withdrawn spec: specs/%s still carries %s for a withdrawn recipe"
                             % (name, ", ".join(carries)))
            elif any(k not in ("id", "t", "withdrawn", "note") for k in rec):
                fails.append("withdrawn spec: specs/%s has fields beyond a withdrawal note" % name)
    dj = (ROOT / "assets/data.js").read_text(encoding="utf-8")
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8") if (ROOT / "sitemap.xml").exists() else ""
    hubs = {}
    for f in list(ROOT.glob("*/index.html")) + list(ROOT.glob("index.html")):
        hubs[f] = f.read_text(encoding="utf-8")
    for pid in gone:
        if (ROOT / "r" / pid).exists():
            fails.append(f"withdrawn page still in the build: r/{pid}/")
        if f'"id":"{pid}"' in dj:
            fails.append(f"withdrawn page still listed in data.js: {pid}")
        if f"/r/{pid}/" in sm:
            fails.append(f"withdrawn page still in sitemap: {pid}")
        for f, txt in hubs.items():
            if f"/r/{pid}/" in txt:
                fails.append(f"withdrawn page still linked from {f.name if f.name!='index.html' else f.parent.name}: {pid}")
    # dead internal links: any ../r/<id>/ href whose page does not exist
    for f, txt in hubs.items():
        for m in re.finditer(r'\.\./r/([a-z0-9-]+)/', txt):
            pid = m.group(1)
            if not (ROOT / "r" / pid / "index.html").exists():
                fails.append(f"dead recipe link in {f.parent.name or 'root'}: {pid}")


def servescheck():
    """The servings chip must equal the source's servings, unless a scale factor is
    logged in srcqty. Amounts copied 1:1 from a 4-serving source cannot be sold as 6."""
    import json as _j
    src = _audit("srcserves.json", "serves")
    if not src:
        warns.append("srcserves: no servings record, servings cannot be traced")
        return
    guarded = _citations()
    traced = mism = nderived = 0
    for pid in guarded:
        if pid not in src:
            continue
        rec = src[pid]
        derived = isinstance(rec, dict) and bool(rec.get("basis"))
        want = None if isinstance(rec, str) else (int(round(rec["serves"] * rec.get("factor", 1))) if isinstance(rec, dict) else int(rec))
        traced += 1
        if derived: nderived += 1
        p = ROOT / "r" / pid / "index.html"
        if not p.exists():
            continue
        vis = re.sub(r"<script.*?</script>", "", p.read_text(encoding="utf-8"), flags=re.S)
        if isinstance(rec, str):
            num, _, unit = rec.partition(" ")
            if not re.search(r"<bdi>%s</bdi></b><span>%s</span>" % (re.escape(num), re.escape(unit)), vis):
                mism += 1
                fails.append(f"serves: {pid} has no «{rec}» chip to match its source")
            continue
        m = re.search(r"<bdi>([\u0660-\u0669\d]+)</bdi></b><span>(?:أفراد|فرد|فردين)</span>", vis)
        if not m:
            fails.append(f"serves: {pid} has no servings chip")
            continue
        got = int("".join(str("٠١٢٣٤٥٦٧٨٩".index(c)) if c in "٠١٢٣٤٥٦٧٨٩" else c for c in m.group(1)))
        if got != want:
            mism += 1
            fails.append(f"serves: {pid} says {got} أفراد but its source gives {want}" + ("" if not isinstance(rec, dict) else " (factor %.2f)" % rec.get("factor", 1)))
    print(f"serves: {traced} traced against their source ({traced-nderived} stated by the source, {nderived} derived from the source's own quantities), {mism} mismatched, {len(guarded)-traced} not yet traced")


def guardcheck():
    """A page counts as guarded only when all three artefacts exist for it: a named
    source URL, the source's ingredient rows and the source's servings figure."""
    import json as _j
    def load(p, d):
        try:
            return _j.load(open(p, encoding="utf-8"))
        except Exception:
            warns.append("guard: cannot read %s" % p)
            return d
    src = _citations()
    rows = _audit("srcqty.json", "qty")
    srv = _audit("srcserves.json", "serves")
    full = [p for p in src if p in rows and p in srv]
    part = [p for p in src if p not in rows or p not in srv]
    print("guarded: %d of %d pages carry a source url, its ingredient rows and its servings figure; %d have a source url but incomplete check data"
          % (len(full), len(list((ROOT / "r").glob("*/index.html"))), len(part)))
    live = re.findall(r'\{"id":"([a-z0-9-]+)"', (ROOT / "assets" / "data.js").read_text(encoding="utf-8"))
    uncited = [p for p in live if p not in src]
    print("citations: %d of %d live recipes have a source url; %d have none" % (len(live) - len(uncited), len(live), len(uncited)))
    if part:
        warns.append("guard: %d page(s) are cited to a source but the ratio or serves check has no data for them: %s%s"
                     % (len(part), ", ".join(sorted(part)[:6]), " ..." if len(part) > 6 else ""))


def assetstampcheck(root=None):
    """كل أصل محلي بتشاور عليه أي صفحة لازم ياخد توكن = هاش محتواه، ومفيش أصل من غير توكن.

    الكاش 600 ثانية: توكن قديم أو غايب معناه إن الزاير بيفضل شايف نسخة قديمة من السكريبت أو
    الكتالوج. الفحص بيقرا الملفات نفسها ويطبع كل أصل وعدد الصفحات اللي بتستخدمه.
    """
    root = pathlib.Path(root or ROOT)
    adir = root / "assets"
    # الملفين مش زي بعض: catalog.js متسجّل في ٦٠٩ صفحة، فتوكن عليه بيخلي أي تغيير بيانات
    # يلمس الموقع كله. data.js متسجّل في صفحة واحدة بس (search/index.html)، فالتوكن عليه
    # بيكلّف ملف واحد وبيخلّي البحث يشوف البيانات الجديدة فورًا بدل ما يستنى كاش ٦٠٠ ثانية.
    UNSTAMPED = {"catalog.js"}
    STAMPED_DATA = {"data.js"}
    keys = {}
    if adir.is_dir():
        for f in sorted(adir.iterdir()):
            if f.is_file() and f.suffix in (".js", ".css") and f.name not in UNSTAMPED and f.name not in STAMPED_DATA:
                keys[f.name] = hashlib.md5(f.read_bytes()).hexdigest()[:8]
    if not keys:
        fails.append("stamp: no local assets found under assets/")
        return
    REF = re.compile(r'(?:src|href)="([^"]*?assets/([A-Za-z0-9._-]+\.(?:js|css)))(\?v=([0-9a-z]*))?"')
    use, bad, pages = {}, [], 0
    for page in sorted(root.rglob("*.html")):
        if "docs" in page.relative_to(root).parts:
            continue
        txt = page.read_text(encoding="utf-8")
        refs = REF.findall(txt)
        if not refs:
            continue
        pages += 1
        for whole, name, _q, tok in refs:
            use[name] = use.get(name, 0) + 1
            want = keys.get(name)
            if want is None and name not in UNSTAMPED and name not in STAMPED_DATA:
                bad.append("%s: %s is not a local asset file" % (page.relative_to(root), name))
            elif name in UNSTAMPED:
                # catalog.js من غير توكن: التوكن عليه بيخلي أي تغيير بيانات يلمس ٦٠٩ صفحة
                if tok:
                    bad.append("%s: %s carries a token (%s) — catalog.js ships unstamped"
                               % (page.relative_to(root), name, tok))
            elif name in STAMPED_DATA:
                # data.js لازم توكن مطابق للملف نفسه: من غيره البحث بيقدم بيانات قديمة ٦٠٠ ثانية
                want_tok = hashlib.md5((adir / name).read_bytes()).hexdigest()[:8]
                if not tok:
                    bad.append("%s: %s has no token — the page would serve cached data for up to 600s"
                               % (page.relative_to(root), name))
                elif tok != want_tok:
                    bad.append("%s: %s?v=%s != %s (stale data token)"
                               % (page.relative_to(root), name, tok, want_tok))
            elif not tok:
                bad.append("%s: %s has no token" % (page.relative_to(root), name))
            elif tok != want:
                bad.append("%s: %s?v=%s != %s" % (page.relative_to(root), name, tok, want))
    data_tok = hashlib.md5((adir / "data.js").read_bytes()).hexdigest()[:8] if (adir / "data.js").is_file() else "?"
    print("stamp: %d page(s), %d asset(s): %s" % (
        pages, len(use), ", ".join("%s=%s on %d" % (n, keys.get(n, data_tok if n in STAMPED_DATA else "?"), c)
                                   for n, c in sorted(use.items()))))
    for b in bad[:8]:
        fails.append("stamp: " + b)
    if bad:
        print("stamp: %d reference(s) with a stale or missing token" % len(bad))


def ingshaperowscheck():
    """صفوف المكوّنات بتتقري في الشكلين: الأزواج (ing-q + ing-n) والنص الجديد في خلية واحدة.

    الفحص بيتأكد إن كل صف طالع منه كمية واسم، عشان أي فحص بيقرا المقادير (العدّاد، النسب،
    المقارنة مع المصدر) مايفوّتش صف مكتوب بشكل تاني. الصفوف الناقصة بتفشل، والشكلين بيتطبعوا.
    """
    QTY = re.compile(r"^\s*(?:[\d\u0660-\u0669\u00bd\u00bc\u00be\u2153\u2154]|نصف|ربع|تلت|حسب|رشة|حفنة|كوب|ملعقة|ملعقتين|كوبين)")
    pairs = plain = guides = 0
    bad = []
    for page in sorted((ROOT / "r").glob("*/index.html")):
        html = page.read_text(encoding="utf-8")
        m = re.search(r'<ul class="ings">(.*?)</ul>', html, re.S)
        if not m:
            # صفحة شرح مش وصفة (زي زيتون مخلل: إيه اللي بيحميه): مالهاش مقادير ولا خطوات
            if not re.search(r'<ol class="steps">', html):
                guides += 1
                continue
            bad.append("%s: no ingredient list" % page.parent.name)
            continue
        for row in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S):
            q = re.search(r'class="ing-q"[^>]*>(.*?)</span>', row, re.S)
            nm = re.search(r'class="ing-n"[^>]*>(.*?)</span>', row, re.S)
            if q or nm:
                pairs += 1
                qv = re.sub(r"<[^>]+>", " ", q.group(1)) if q else ""
                nv = re.sub(r"<[^>]+>", " ", nm.group(1)) if nm else ""
                if not qv.strip() or not nv.strip():
                    bad.append("%s: row without a quantity or a name: %s" % (
                        page.parent.name, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row)).strip()[:50]))
                continue
            plain += 1
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row)).strip()
            if not QTY.match(txt) or len(txt.split()) < 2:
                bad.append("%s: plain row with no readable quantity and name: %s" % (page.parent.name, txt[:50]))
    print("ingredient rows: %d pair-shape, %d plain-text, %d unusable; %d guide page(s) skipped"
          % (pairs, plain, len(bad), guides))
    for b in bad[:6]:
        fails.append("ingredient row: " + b)


def numericgapcheck():
    """الوصفات اللي خطوة طهي فيها بتذكر الفرن من غير حرارة مئوية: بتتطبع كقايمة معروفة، مش فشل.

    القاعدة: الوصفة بتتشال لو الطبق نفسه مالهوش مصدر موثوق بمقادير كاملة، أو لو الخطوة الرئيسية
    مالهاش أي معيار استواء ولا وقت ولا حرارة خالص. نقص رقم واحد (حرارة أو وقت) معناه إنها تفضل
    وتتكتب في القايمة دي لحد ما نلاقي مصدر.
    """
    gaps = []
    for page in sorted((ROOT / "r").glob("*/index.html")):
        s = page.read_text(encoding="utf-8")
        vis = re.sub(r"<script.*?</script>", "", s, flags=re.S)
        steps = [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<li[^>]*>(.*?)</li>", vis, re.S)]
        cook = [x for x in steps if not re.search(r"التسخين|تسخين|تاني يوم|إعادة|الباقي|قبل التقديم|فرن دافي|فرن دافئ|هتحتاجي", x) and not re.match(r"^\s*[\d\u0660-\u0669]+\s*دقيق", x)]
        oven = [x for x in cook if re.search(r"(?:^|\s)(?:ال)?فرن(?![\u0621-\u064a])", x)]
        if not oven:
            continue
        allcook = " ".join(cook)
        has_temp = (re.search(r"\d{2,3}\s*(?:درجة|°)", allcook)
                    or re.search(r"درجة[^.]{0,15}?\(?([12]\d\d|300)", allcook)
                    or re.search(r"(?:فرن|حرارة|اخبز)[^.]{0,40}?(?<!\d)([12]\d\d|300)(?!\d)", allcook))
        if not has_temp:
            gaps.append(page.parent.name)
    print("numeric gaps: %d recipe(s) have an oven cooking step with no temperature" % len(gaps))
    if gaps:
        warns.append("numeric gap (known, not a failure): oven step with no temperature: " + ", ".join(gaps))

def _numeric_gap_hits(entries, pages_root):
    """(lines, bad) for the declared gaps: each one must still match the page the reader sees."""
    lines, bad = [], []
    for e in entries:
        pid = e.get("page") or "?"
        page = pathlib.Path(pages_root) / pid / "index.html"
        if not page.is_file():
            bad.append("%s: declared numeric gap points at a page that does not exist" % pid)
            continue
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", recipe_body(vis)))
        want = re.sub(r"\s+", " ", e.get("text") or "").strip()
        if not want:
            bad.append("%s: declared numeric gap has no text to check against the page" % pid)
            continue
        if want not in txt:
            bad.append("%s: declared numeric gap no longer matches the page text (%s)" % (pid, e.get("item") or "?"))
            continue
        lines.append("%s - %s" % (pid, e.get("why") or e.get("item") or "?"))
    return lines, bad


def sectioncheck():
    """الليد بيقول منطقة، والداتا المنظمة لازم تقول مطبخ — مش فئة.

    الصفحة اللي ليدها «عماني» وrecipeCuisine «أكلات تراثية» بتقول حاجتين مختلفين في نفس الصفحة،
    والجيت مابيمسكهاش لو القسم مش سعودي.
    """
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import fix_section as fs
    bad = []
    for page in sorted(ROOT.glob("r/*/index.html")):
        rid = page.parent.name
        text = page.read_text(encoding="utf-8")
        region = fs.lead_region(text)
        cuisine = fs.REGION_CUISINE.get(region)
        if not cuisine:
            continue
        m = re.search(r'"recipeCuisine":"([^"]*)"', text)
        cur = m.group(1) if m else ""
        if cur in fs.NO_CUISINE:
            bad.append("%s: lead says «%s» but recipeCuisine is «%s»" % (rid, region, cur))
    for b in bad:
        fails.append("section: %s" % b)
    if not bad:
        print("section: every page whose lead names a region carries a cuisine, not a category")


def sitemaplastmodcheck():
    """A sitemap date must be the page's last real content change, not the generator's clock.

    Read from git: the newest commit whose page text differs from its parent's, with cache keys
    stripped so a token-only rewrite does not count. A shallow clone has no history, so it says so
    instead of failing every url.
    """
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import sitemaplastmod as sl
    if not sl.history_available():
        warns.append("sitemap lastmod: no git history in this checkout (shallow clone), the dates were not checked")
        return
    bad = sl.diffs()
    for loc, want, got in bad:
        fails.append("sitemap lastmod: %s - the page's history says %s, the sitemap says %s" % (loc, want, got))
    badp = sl.page_diffs()
    for path, want, schema, reader in badp:
        fails.append("page date: %s - its history says %s, the schema says %s, the reader sees %s"
                     % (path, want, schema, reader))
    if not bad and not badp:
        print("sitemap lastmod: every url's date matches its page's own history, and every page's "
              "dateModified and reader date match it too")


def sourceseepcheck():
    """A reader never sees our sourcing: no note about the source in the published text.

    The recipe pages carry the reader's recipe, not the audit trail. A phrase like «زي نسبة المرجع»
    or «(ده وقت المرجع)» is an internal note that leaked into the page, and it is exactly the class
    of leak that reached reader text before. The check reads the visible html only, so a comment in
    the markup or the JSON-LD is not what it is looking for.
    """
    PAT = re.compile(r"(المرجع|المصدر|بحسب المرجع|بحسب المصدر|حسب المرجع|حسب المصدر|نسبة المرجع|"
                     r"وقت المرجع|مقادير المرجع|المصدر بيقول|المرجع بيقول)")
    for page in sorted((ROOT / "r").glob("*/index.html")):
        vis = re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        vis = re.sub(r"<[^>]+>", " ", vis)
        for m in PAT.finditer(vis):
            fails.append("%s: a note about the source is in the reader's text: «%s»"
                         % (page.parent.name, m.group(0)))


def fixerscleancheck():
    """The tree must already carry what the fixer chain would write, or the next publish drifts.

    tools/publish.py runs the fixers (meal_tags, hubsync, fix_plurals, fix_numerals, ...) before the
    gate, so a commit made without them leaves the repository different from its own generator, and
    every later publish re-discovers the same corrections. This runs fix_plurals in its dry-run mode
    and refuses a push that still has pending rewrites. It reads only; nothing is written.
    """
    import subprocess as _sp
    r = _sp.run([sys.executable, str(ROOT / "tools" / "fix_plurals.py"), "--dry-run"],
                cwd=str(ROOT), capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"plurals: (\d+) rewrite", out)
    n = int(m.group(1)) if m else 0
    if n:
        sample = [ln.strip() for ln in out.splitlines() if "->" in ln][:3]
        fails.append("fixers: %d pending plural rewrite(s) - run python3 tools/fix_plurals.py and commit"
                     " it (%s)" % (n, " | ".join(sample)))
    else:
        print("fixers: no pending plural rewrites")


def stepidscheck():
    """Every step has an anchor, and its HowToStep points at that anchor.

    A step the reader can link to is a step a search engine can match to the page: <li id="step-N">
    on the page and "url": "<page>#step-N" on the HowToStep with the same N. The ids and the urls are
    written by tools/stepids.py from the page itself, so this check only has to confirm they agree -
    and that no page lost a step id when someone edited it by hand.
    """
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import stepids as si
    bad = 0
    for page in sorted((ROOT / "r").glob("*/index.html")):
        txt = page.read_text(encoding="utf-8")
        sb = si.steps_block(txt)
        canon = si.canonical(txt)
        if not sb:
            continue
        ids = re.findall(r'<li[^>]*id="(step-\d+)"', sb.group(1))
        count = len(re.findall(r"<li[^>]*>", sb.group(1)))
        if len(ids) != count:
            fails.append("%s: %d step(s) and %d id(s) - a step has no anchor" % (page.parent.name, count, len(ids)))
            bad += 1
            continue
        if '"@type":"Recipe"' not in txt or not canon:
            continue
        for i in range(1, count + 1):
            if ('%s#step-%d"' % (canon, i)) not in txt:
                fails.append("%s: step %d has no url pointing at #step-%d in its HowToStep" % (page.parent.name, i, i))
                bad += 1
                break
    if not bad:
        print("step ids: every step has an anchor and its HowToStep points at it")


def specscheck():
    """A spec is build input and must never reach the published site, nor carry its source url.

    Two rules, both about the same thing: the repo is public and the mirror is what a reader can
    download. A spec under docs/ is a leaked build file, and a url inside a spec is the source
    address published outside the ledger (audit/sources.json is the one place urls live).
    """
    import json as _j
    specs = ROOT / "specs"
    if not specs.is_dir():
        fails.append("specs: no specs/ folder - the build input is missing")
        return
    if (ROOT / "docs" / "specs").exists():
        fails.append("specs: docs/specs exists - the mirror published the build input")
    for p in (ROOT / "docs").rglob("*.json"):
        if "specs" in p.relative_to(ROOT / "docs").parts:
            fails.append("specs: %s is published inside the mirror" % p.relative_to(ROOT).as_posix())
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8") if (ROOT / "sitemap.xml").exists() else ""
    if "/specs/" in sm:
        fails.append("specs: sitemap.xml lists a /specs/ url")
    n = 0
    for p in sorted(specs.rglob("*.json")):
        n += 1
        raw = p.read_text(encoding="utf-8")
        rel = p.relative_to(ROOT).as_posix()
        if '"src"' in raw or "https://" in raw or "http://" in raw:
            fails.append("specs: %s carries a source url - urls live in audit/sources.json" % rel)
        try:
            _j.loads(raw)
        except Exception as e:
            fails.append("specs: %s does not parse (%s)" % (rel, e))
    print("specs: %d file(s) in specs/, none published" % n)


def docsmirrorcheck():
    """The folder GitHub Pages serves must be the tree, byte for byte.

    docs/ is what the site actually publishes, and the root pages are only its source. A change that
    lands in r/ but never reaches docs/r/ ships nothing at all - the reader gets the old page while
    every other check passes. That is what happened once with the step ids, so the gate now refuses
    a tree whose mirror is behind.
    """
    import subprocess as _sp
    r = _sp.run([sys.executable, str(ROOT / "tools" / "deploy_docs.py"), "--check"],
                cwd=str(ROOT), capture_output=True, text=True)
    out = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
    if r.returncode != 0:
        fails.append("docs mirror: docs/ is not the tree - run python3 tools/deploy_docs.py --write"
                     + ((" (" + " | ".join(out[-3:]) + ")") if out else ""))
    else:
        print(out[-1] if out else "docs mirror: identical to the tree")


def numericgapfilecheck():
    """A number the source does not give is declared, not invented.

    audit/numeric-gaps.json lists every quantity a live recipe needs and its source does not supply.
    The page states it in words a cook can measure ("مية مغلية كفاية تغمر البصل"), the entry records
    why, and this check re-reads the rendered page: if the declared wording is gone, the gate fails,
    so a declared gap cannot quietly turn into a made-up figure. Entries are printed on every run.
    """
    f = ROOT / "audit" / "numeric-gaps.json"
    if not f.is_file():
        fails.append("numeric gaps: audit/numeric-gaps.json is missing")
        print("numeric gaps (declared): file missing")
        return
    data = json.loads(f.read_text(encoding="utf-8"))
    entries = data.get("gaps") or []
    lines, bad = _numeric_gap_hits(entries, ROOT / "r")
    print("numeric gaps (declared): %d entr%s" % (len(entries), "y" if len(entries) == 1 else "ies"))
    for ln in lines:
        print("  numeric gap (declared): " + ln)
    for b in bad:
        fails.append("numeric gaps: " + b)
        print("  FAIL: " + b)
    if lines:
        warns.append("numeric gap (declared, known, not a failure): " + " | ".join(lines))


def prove_numeric_gaps():
    """Fixtures: a declared gap whose wording is on the page passes; a drifted one fails."""
    import tempfile
    page = '<html><body><main id="main"><h1>x</h1><ol><li>%s</li></ol></main></body></html>'
    with tempfile.TemporaryDirectory() as d:
        for pid, wording in (("ok", "ضيف ميّة مغلية كفاية تغمر البصل"), ("drift", "ضيف 4 أكواب ميّة")):
            (pathlib.Path(d) / pid).mkdir()
            (pathlib.Path(d) / pid / "index.html").write_text(page % wording, encoding="utf-8")
        entries = [{"page": "ok", "item": "مية النقع", "why": "w", "text": "كفاية تغمر البصل"},
                   {"page": "drift", "item": "مية النقع", "why": "w", "text": "كفاية تغمر البصل"},
                   {"page": "ghost", "item": "مية النقع", "why": "w", "text": "كفاية تغمر البصل"}]
        lines, bad = _numeric_gap_hits(entries, d)
    print("prove-numeric-gaps: matched=%d, tripped=%d" % (len(lines), len(bad)))
    for b in bad:
        print("  TRIP: " + b)
    ok = len(lines) == 1 and len(bad) == 2 and lines[0].startswith("ok -")
    print("prove-numeric-gaps:", "PASS" if ok else "FAIL")
    return ok


def privacycheck():
    """سياسة الخصوصية لازم تقول اللي الكود بيعمله فعلًا: تخزين محلي في المتصفح، والكلام في اللينك.

    مطبخ الإنقاذ (assets/enkaz.js) بيحفظ النص في localStorage وبيحطه في الـURL كـp=، والزائر
    لما يدوس «شاركي» بيشارك اللينك اللي فيه كلامه. صفحة سياسة الخصوصية لازم تذكر الاتنين،
    وإلا تبقى ناقصة على موقع عليه إعلانات. الفحص بيقرا الكود والصفحة، مش نية حد.
    """
    js = ROOT / "assets" / "enkaz.js"
    page = ROOT / "privacy" / "index.html"
    if not js.is_file() or not page.is_file():
        fails.append("privacy: assets/enkaz.js or privacy/index.html is missing")
        return
    code = js.read_text(encoding="utf-8")
    vis = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ",
                  re.sub(r"<(script|style).*?</\1>", "", page.read_text(encoding="utf-8"), flags=re.S)))
    needs = []
    if "localStorage" in code:
        needs.append(("localStorage" in vis,
                      "the rescue-kitchen text is stored in the visitor's browser (localStorage)"))
    if re.search(r"q\.push\('p='", code) or "history.replaceState" in code:
        needs.append(("لينك" in vis and re.search(r"اسمه\s*p\b|\bp=", vis) is not None,
                      "the text goes into the page URL as p= and into the link the reader shares"))
    missing = [why for ok, why in needs if not ok]
    print("privacy: %d disclosure(s) required by the code, %d missing" % (len(needs), len(missing)))
    for why in missing:
        fails.append("privacy: the page does not say that " + why)


def ledgerrecordcheck():
    """الليدجر المتعقَّب (audit/withdrawn.json) لازم يطابق قايمة الـwithdrawn في gate-record.json.

    السجل بيتولّد من الليدجر الشغّال بـtools/make_gate_record.py؛ لو الليدجر اتوسّع والسجل لأ،
    الفحص بيعلن الفرق كتحذير (مش فشل) لحد ما يتولّد السجل من جديد في شجرة النشر.
    """
    import json as _j
    try:
        led = _j.loads((ROOT / "audit" / "withdrawn.json").read_text(encoding="utf-8"))
        rec = _j.loads((ROOT / "audit" / "gate-record.json").read_text(encoding="utf-8"))
    except Exception:
        return
    want = sorted(e.get("page") for e in (led.get("entries") or []) if e.get("page"))
    have = sorted(rec.get("withdrawn") or [])
    if want != have:
        miss = [x for x in want if x not in have]
        warns.append("ledger/record: audit/withdrawn.json has %d entries, audit/gate-record.json has %d%s - run tools/make_gate_record.py in the publishing clone and commit it"
                     % (len(want), len(have), (" (missing on record: %s)" % ", ".join(miss)) if miss else ""))

def countcheck():
    """Every published count, and every per-page number, must equal data.js."""
    import collections
    raw = (ROOT / "assets/data.js").read_text(encoding="utf-8")
    a = raw.index("[")
    recs, _ = json.JSONDecoder().raw_decode(raw[a:])
    by = collections.defaultdict(list)
    for r in recs:
        by[r["slug"]].append(r)
    total = len(recs)
    for hub, recs_hub in by.items():
        page = ROOT / hub / "index.html"
        if not page.exists():
            fails.append("count: %s has %d recipes in data.js but no hub page" % (hub, len(recs_hub)))
            continue
        s = page.read_text(encoding="utf-8")
        n = len(recs_hub)
        for num in re.findall(r'numberOfItems":(\d+)', s):
            if int(num) != n:
                fails.append("count: %s numberOfItems %s != %d in data.js" % (hub, num, n))
        cards = s.count('class="rcard"')
        if cards != n:
            fails.append("count: %s shows %d cards but data.js has %d recipes" % (hub, cards, n))
        for num in re.findall(r'(\d+) وصفة', s):
            if int(num) != n:
                fails.append("count: %s says %s وصفة but data.js has %d" % (hub, num, n))
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
        if m:
            try:
                d = json.loads(m.group(1))
            except Exception as e:
                fails.append("count: %s json-ld does not parse (%s)" % (hub, str(e)[:40])); d = None
            if d:
                for g in d.get("@graph", []):
                    if g.get("@type") == "ItemList":
                        if len(g.get("itemListElement") or []) != n:
                            fails.append("count: %s ItemList has %d entries, data.js has %d"
                                         % (hub, len(g.get("itemListElement") or []), n))
    for rel in ("index.html", "search/index.html"):
        page = ROOT / rel
        if not page.exists():
            continue
        for num in re.findall(r'(\d+) وصفة', page.read_text(encoding="utf-8")):
            if int(num) != total:
                fails.append("count: %s says %s وصفة but data.js has %d recipes" % (rel, num, total))
    # per-page numbers vs data.js
    by_id = {r["id"]: r for r in recs}
    for pid, r in by_id.items():
        page = ROOT / "r" / pid / "index.html"
        if not page.exists():
            continue
        s = page.read_text(encoding="utf-8")
        vis = re.sub(r"<script.*?</script>", "", s, flags=re.S)
        rows = re.findall(r'class="ing-q"><bdi>([^<]*)</bdi></span> <span class="ing-n">([^<]*)</span>', vis)
        real = len(rows)  # every row the reader sees counts, optional rows included
        m = re.search(r'<b><bdi>(\d+)</bdi></b><span>(?:مكوّن|مكوّنات)</span>', vis)
        if m and int(m.group(1)) != real:
            fails.append("count: %s مكوّن chip %s != %d real ingredients" % (pid, m.group(1), real))
        if re.search(r'"totalTime":"PT\d+M"', s):
            # الوقت الكلي = وقت الشغل (data.js) + فترة الانتظار لو الصفحة عليها سطر راحة
            want = rest.total_minutes(pid, r["time"])
            if '"totalTime":"PT%dM"' % want not in s:
                fails.append("count: %s json-ld totalTime != data.js %d min + rest (expected PT%dM)"
                             % (pid, r["time"], want))
        if '"recipeYield":"%s"' % r["serves"] not in s:
            fails.append("count: %s json-ld recipeYield != data.js %s" % (pid, r["serves"]))
        chipm = re.search(r'<b><bdi>(\d+)</bdi></b><span>(?:دقيقة|دقائق)</span>', vis)
        if chipm and int(chipm.group(1)) != r["time"]:
            fails.append("count: %s chip says %s دقيقة, data.js says %d" % (pid, chipm.group(1), r["time"]))
        for tag in ('name="description" content="', 'property="og:description" content="'):
            mm2 = re.search(re.escape(tag) + r'([^"]*)"', s)
            if mm2:
                nums = re.findall(r'(\d+) دقيقة', mm2.group(1))
                if nums and int(nums[0]) != r["time"]:
                    fails.append("count: %s meta says %s دقيقة, data.js says %d" % (pid, nums[0], r["time"]))
        ldm = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
        if ldm:
            try:
                ldd = json.loads(ldm.group(1))
            except Exception:
                ldd = None
            for g in (ldd or {}).get("@graph", []):
                if g.get("@type") != "Recipe":
                    continue
                nums = re.findall(r'(\d+) دقيقة', g.get("description") or "")
                if nums and int(nums[0]) != r["time"]:
                    fails.append("count: %s json-ld description says %s دقيقة, data.js says %d" % (pid, nums[0], r["time"]))


def linkcheck():
    """Every relative href on every recipe page and hub resolves to a real file."""
    pages = list((ROOT / "r").glob("*/index.html")) + list(ROOT.glob("*/index.html")) + [ROOT / "index.html", ROOT / "404.html"]
    bad = 0
    for page in pages:
        s = page.read_text(encoding="utf-8")
        for href in re.findall(r'href="([^"]+)"', s):
            if href.startswith(("#", "mailto:", "http", "tel:")):
                continue
            h = href.split("#")[0].split("?")[0]
            if not h:
                continue
            if h.startswith("/akl-el-naharda/"):
                target = ROOT / h[len("/akl-el-naharda/"):]
            elif h.startswith("/"):
                continue
            else:
                target = (page.parent / h).resolve()
            if not target.exists():
                bad += 1
                if bad <= 8:
                    fails.append("link: %s -> %s (404)" % (page.relative_to(ROOT), href))
    if bad > 8:
        fails.append("link: %d dead relative hrefs in total" % bad)


def canoncheck():
    # every recipe page must declare its own directory url as canonical, og:url and og:image
    import re as _re
    base = "https://anobosha1998-cloud.github.io/akl-el-naharda/"
    base = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
    try:
        aliases = json.loads((ROOT / "audit" / "canonical-aliases.json").read_text(encoding="utf-8"))
    except Exception:
        aliases = {}
    for page in sorted((ROOT / "r").glob("*/index.html")):
        pid = page.parent.name
        h = page.read_text(encoding="utf-8")
        want = base + "r/%s/" % pid
        if pid in aliases:
            # a deliberately merged duplicate: it must point at the page we kept
            want = base + "r/%s/" % aliases[pid]["target"]
        can = _re.search(r'<link rel="canonical" href="([^"]+)"', h)
        ogu = _re.search(r'<meta property="og:url" content="([^"]+)"', h)
        ogi = _re.search(r'<meta property="og:image" content="([^"]+)"', h)
        if not can:
            fails.append("canonical: %s has no canonical link" % pid); continue
        if can.group(1) != want:
            fails.append("canonical: %s points at %s, should be %s" % (pid, can.group(1), want))
        if not ogu:
            fails.append("canonical: %s has no og:url" % pid)
        elif ogu.group(1) != want:
            fails.append("canonical: %s og:url is %s, should be %s" % (pid, ogu.group(1), want))
        if ogi and pid not in aliases and ("assets/og/%s.jpg" % pid) not in ogi.group(1):
            fails.append("canonical: %s og:image is %s" % (pid, ogi.group(1)))
    # internal links must use directory urls, never /index.html
    for page in sorted(_html()):
        h = page.read_text(encoding="utf-8")
        for m in _re.finditer(r'href="([^"]*index\.html)"', h):
            href = m.group(1)
            fails.append("dirlink: %s links to %s" % (page.relative_to(ROOT), href))
            break


def stepcountcheck():
    """The steps a page shows and the steps data.js hands to search and the planner must be the same list."""
    import re as _re
    try:
        raw = (ROOT / "assets/data.js").read_text(encoding="utf-8")
        recs, _ = json.JSONDecoder().raw_decode(raw[raw.index("["):])
    except Exception:
        return
    byid = {r.get("id"): r for r in recs}
    for page in sorted((ROOT / "r").glob("*/index.html")):
        pid = page.parent.name
        vis = _re.sub(r"<script.*?</script>", "", page.read_text(encoding="utf-8"), flags=_re.S)
        ol = _re.search(r'<ol[^>]*steps[^>]*>(.*?)</ol>', vis, _re.S)
        if not ol or pid not in byid:
            continue
        page_steps = [x for x in _re.findall(r"<li[^>]*>(.*?)</li>", ol.group(1), _re.S)]
        data_steps = byid[pid].get("steps") or []
        if len(page_steps) != len(data_steps):
            fails.append("stepcount: %s page shows %d steps, data.js has %d" % (pid, len(page_steps), len(data_steps)))


def punctcheck():
    """No double space or space before a full stop in any meta or og description."""
    import re as _re
    for page in sorted(_html()):
        h = page.read_text(encoding="utf-8")
        for m in _re.finditer(r'<meta[^>]+content="([^"]*)"', h):
            c = m.group(1)
            if _re.search(r"\s+\.", c) or "  " in c:
                fails.append("punct: %s has a stray space before a full stop or a double space" % page.relative_to(ROOT))
                break


def sitemapcheck():
    """The sitemap must list every recipe page and hub, and must not list noindex tool pages."""
    import re as _re
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    locs = set(_re.findall(r"<loc>([^<]+)</loc>", sm))
    base = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
    for page in sorted((ROOT / "r").glob("*/index.html")):
        pid = page.parent.name
        u = base + "r/%s/" % pid
        h = page.read_text(encoding="utf-8")
        try:
            aliases = json.loads((ROOT / "audit" / "canonical-aliases.json").read_text(encoding="utf-8"))
        except Exception:
            aliases = {}
        indexed = ('name="robots" content="noindex' not in h) and (pid not in aliases)
        if indexed and u not in locs:
            fails.append("sitemap: %s is missing" % u)
    for sec in ("masry","helw","snacks","italy","faransi","lubnani","iraqi","turath","saudi","saudi-helw","emirati","badayel","boaqy","hiyal","advertise"):
        u = base + sec + "/"
        if (ROOT / sec / "index.html").exists() and u not in locs:
            fails.append("sitemap: hub %s is missing" % u)
    for sec in ("search","mafdalat","andiaeh","planner","wheel","nafsi"):
        u = base + sec + "/"
        if u in locs:
            fails.append("sitemap: noindex page %s is still listed" % u)
    # a listed url must exist on disk
    for u in locs:
        rel = u[len(base):]
        p2 = ROOT / rel / "index.html" if rel else ROOT / "index.html"
        if not p2.exists():
            fails.append("sitemap: %s does not exist" % u)


def metagapscheck():
    """Share tags and structured data must be complete on every page."""
    import re as _re
    for page in sorted(_html()):
        h = page.read_text(encoding="utf-8")
        for tag in ('name="twitter:card"', 'name="twitter:title"', 'name="twitter:description"', 'name="twitter:image"', 'property="og:title"', 'property="og:description"', 'property="og:image"'):
            if tag not in h:
                fails.append("meta: %s has no %s" % (page.relative_to(ROOT), tag))
        if '"recipeCategory"' in h:
            fails.append("meta: %s still carries recipeCategory" % page.relative_to(ROOT))
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    h1 = _re.search(r"<h1[^>]*>(.*?)</h1>", home, _re.S)
    if h1 and 'class="sr-only"' not in h1.group(1):
        fails.append("meta: the homepage h1 carries no real text")


def metaparitycheck():
    """Each Twitter field must equal its Open Graph twin, not merely exist.

    metagapscheck only proves the tags are there; a page built from the wrong template can carry the
    right og:title and a stale twitter:title. tools/fix_twitter.py writes them, this proves it.
    """
    pairs = (("og:title", "twitter:title"), ("og:description", "twitter:description"),
             ("og:image", "twitter:image"))
    for page in sorted(_html()):
        if "/audit/" in str(page):
            continue
        h = page.read_text(encoding="utf-8")
        for og, tw in pairs:
            mo = re.search(r'<meta property="%s" content="([^"]*)"' % re.escape(og), h)
            mt = re.search(r'<meta name="%s" content="([^"]*)"' % re.escape(tw), h)
            if not mo or not mt:
                continue
            if mo.group(1) != mt.group(1):
                fails.append("meta: %s %s does not match %s" % (page.relative_to(ROOT), tw, og))


if __name__ == "__main__":
    if "--prove-numeric-gaps" in sys.argv:
        sys.exit(0 if prove_numeric_gaps() else 1)
    if "--prove-preserve" in sys.argv:
        bad = prove_preserve()
        print("prove-preserve:", "FAIL" if fails else "PASS")
        sys.exit(1 if fails else 0)
    mode = "live" if "--live" in sys.argv else "local"
    # غطاء فحص المصادر: بيتطبع في سطر الملخص، لأن PASS من غير مصادر مش PASS كامل
    _src = "not run (live mode)"
    n = live() if mode == "live" else None
    if mode == "local":
        if not inputscheck():
            print("local gate: FAIL (inputs missing)")
            sys.exit(1)
        urls, ids = local()
        ortho()
        metacheck()
        ledgerrecordcheck()
        numericgapcheck()
        privacycheck()
        assetstampcheck()
        ingshaperowscheck()
        numericgapfilecheck()
        specscheck()
        docsmirrorcheck()
        stepidscheck()
        fixerscleancheck()
        sourceseepcheck()
        sitemaplastmodcheck()
        yieldcheck()
        sectioncheck()
        cardtimecheck()
        servedtreecheck()
        hubcheck()
        datacheck()
        tagmapcheck()
        numeralcheck()
        citationscheck()
        ratiocheck()
        liquidcheck()
        stepqtycheck()
        fitcheck()
        withdrawncheck()
        servescheck()
        guardcheck()
        recordcheck()
        guardintegrity()
        countcheck()
        canoncheck()
        stepcountcheck()
        punctcheck()
        sitemapcheck()
        metagapscheck()
        metaparitycheck()
        linkcheck()
        hackcheck()
        preservecheck()
        try:
            import json as _j
            _al = _j.loads((ROOT / "audit" / "canonical-aliases.json").read_text(encoding="utf-8"))
        except Exception:
            _al = {}
        _pages = len(list((ROOT / "r").glob("*/index.html")))
        print(f"local: {ids} recipes in data.js, {urls} sitemap urls, {_pages} recipe urls on disk")
        for _pid, _v in _al.items():
            warns.append("merged duplicate: r/%s is a live url whose canonical points at r/%s" % (_pid, _v["target"]))
        # البطاقات جزء من البوابة: أي مسار بيمشي على gate بيقف لو بطاقة وصفة مش مطابقة لصفحتها
        _cc = subprocess.run([sys.executable, str(ROOT / "tools" / "cardcheck.py")],
                             capture_output=True, text=True)
        _ccl = (_cc.stdout or "").strip().splitlines()
        print(_ccl[-1] if _ccl else "")
        if _cc.returncode != 0:
            fails.extend(l[5:].strip() for l in _ccl if l.startswith("FAIL "))
        # أي صفحة عليها سطر راحة لازم يكون في بياناتها المهيكلة totalTime مسنود (شغل + راحة)
        _rc = subprocess.run([sys.executable, str(ROOT / "tools" / "restcheck.py")],
                             capture_output=True, text=True)
        _rcl = (_rc.stdout or "").strip().splitlines()
        print(_rcl[-1] if _rcl else "")
        if _rc.returncode != 0:
            fails.extend(l[5:].strip() for l in _rcl if l.startswith("FAIL "))
        # كلمة البلد في keywords لازم تطابق قسم الصفحة (صفحة سعودية بكلمة «مصري» = تضليل)
        _kw = subprocess.run([sys.executable, str(ROOT / "tools" / "keywordscheck.py")],
                             capture_output=True, text=True)
        _kwl = (_kw.stdout or "").strip().splitlines()
        print(_kwl[0] if _kwl else "")
        if _kw.returncode != 0:
            fails.extend(l[5:].strip() for l in _kwl if l.startswith("FAIL "))
        # data.js لازم يطابق الصفحات: أي انحراف يوقف البوابة لحد ما المولّد يزامنه
        _ig = subprocess.run([sys.executable, str(ROOT / "tools" / "ingsync.py"), "--check"],
                             capture_output=True, text=True)
        _igl = (_ig.stdout or "").strip().splitlines()
        print(_igl[0] if _igl else "")
        if _ig.returncode != 0:
            fails.append("ingsync: the published ingredient rows and the JSON-LD ingredient list differ (run tools/ingsync.py --write)")
        _tp = subprocess.run([sys.executable, str(ROOT / "tools" / "tipsync.py"), "--check"],
                             capture_output=True, text=True)
        _tpl = (_tp.stdout or "").strip().splitlines()
        print(_tpl[0] if _tpl else "")
        if _tp.returncode != 0:
            fails.append("tipcheck: the visible tip and the JSON-LD tip differ (run tools/tipsync.py --write)")
        _sd = subprocess.run([sys.executable, str(ROOT / "tools" / "syncdata_from_pages.py"), "--check"],
                             capture_output=True, text=True)
        _sdl = (_sd.stdout or "").strip().splitlines()
        print(_sdl[-1] if _sdl else "")
        if _sd.returncode != 0:
            fails.append("syncdata: data.js does not match the pages (run tools/syncdata_from_pages.py --write)")
        # أي ملف .js غير صالح بيوقف البحث والجدول للزائر، فالبوابة بتفشل معاه
        _jc = subprocess.run([sys.executable, str(ROOT / "tools" / "jscheck.py")],
                             capture_output=True, text=True)
        _jcl = (_jc.stdout or "").strip().splitlines()
        print(_jcl[-1] if _jcl else "")
        if _jc.returncode != 0:
            fails.extend(l[5:].strip() for l in _jcl if l.startswith("FAIL "))
        # الكتالوج اللي الصفحات بتحمّله لازم يبقى مبني من data.js نفسه، مش نسخة قديمة
        _cat = subprocess.run([sys.executable, str(ROOT / "tools" / "slimcatalog.py"), "--check"],
                              capture_output=True, text=True)
        _catl = (_cat.stdout or "").strip().splitlines()
        print(_catl[-1] if _catl else "")
        if _cat.returncode != 0:
            fails.append("catalog: assets/catalog.js is not what data.js builds (run tools/slimcatalog.py)")
        _info = info_pages()
        if _pages != ids + len(_al) + len(_info):
            fails.append("count: %d recipe urls on disk, expected %d data.js recipes + %d merged duplicates + %d informational pages"
                         % (_pages, ids, len(_al), len(_info)))
    else:
        print(f"live: {n} urls fetched")
    # فحص المصادر جوه البوابة، مش أداة بتتفتكر: الخريطة مش متعقّبة (الريبو عام)، فلو مش موجودة
    # البوابة بتعلنها في سطر الملخص بدل ما تطبع PASS كأن المصادر اتفحصت
    # استثناءات كارت الحفظ: لازم يكون لها تاريخ انتهاء، والبوابة تفشل لو التاريخ عدّى
    _exc = ROOT / "audit" / "keep-card-exceptions.json"
    if _exc.exists():
        try:
            _holds = json.loads(_exc.read_text(encoding="utf-8")).get("holds", [])
        except ValueError:
            _holds = []
            fails.append("keep-card exceptions: audit/keep-card-exceptions.json is not valid json")
        _today = datetime.date.today()
        for _h in _holds:
            try:
                _rb = datetime.date.fromisoformat(str(_h.get("remove_by", "")))
            except ValueError:
                fails.append("keep-card exception %s: remove_by missing or not yyyy-mm-dd" % _h.get("id"))
                continue
            if _rb < _today:
                fails.append("keep-card exception %s expired on %s and is still in the tree — decide it and remove it"
                             % (_h.get("id"), _rb))
        print("keep-card exceptions: %d active (all inside their remove_by date)" % len(_holds))
    if mode == "local":
        if (ROOT / "audit" / "sources.json").exists():
            _sc = subprocess.run([sys.executable, str(ROOT / "tools" / "srccheck.py")],
                                 capture_output=True, text=True)
            _scl = (_sc.stdout or "").strip().splitlines()
            for _l in _scl:
                if _l.startswith("sources checked:") or _l.startswith("srccheck:"):
                    print(_l)
            _src = "checked"
            if _sc.returncode != 0:
                fails.append("srccheck: the source map does not pass — %s"
                             % next((l for l in _scl if l.startswith("sources checked:")),
                                    "no summary line"))
        else:
            _src = "absent"
            print("sources: NOT CHECKED — audit/sources.json is not in this checkout (it is untracked by "
                  "design, so a clean clone never has it). This gate run says nothing about the sources.")
    for w in warns[:10]:
        print("warn:", w)
    for f in fails[:40]:
        print("FAIL:", f)
    _srcline = {"checked": "sources checked",
                "absent": "SOURCES NOT CHECKED (no audit/sources.json in this checkout)",
                }.get(_src, "sources %s" % _src)
    print(f"{mode} gate: {'FAIL' if fails else 'PASS'} ({len(fails)} failures) · {_srcline}")
    sys.exit(1 if fails else 0)
