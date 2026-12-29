#!/usr/bin/env python3
"""Give every recipe page the two guidance blocks («قبل ما تبدأي» و«إزاي تحفظي الباقي»), a real
update date and the site-level structured data, without touching the recipe's own words.

The blocks come from tools/guide.py, which reads each recipe's own ingredients and steps. Running
this twice writes the same bytes: every block is removed and rebuilt from the recipe data, never
appended twice.

    python3 tools/rx_recipe.py --dry-run
    python3 tools/rx_recipe.py
"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
sys.path.insert(0, str(ROOT / "tools"))
import guide  # noqa: E402

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

PREP_RE = re.compile(r'\n?  <section class="rc-block prep" id="prep">.*?</section>\n', re.S)
KEEP_RE = re.compile(r'\n?  <section class="rc-block keep" id="keep">.*?</section>\n', re.S)
JUMP_RE = re.compile(r'  <nav class="recipe-jumps".*?</nav>\n', re.S)
RUPD_RE = re.compile(r'\n?      <p class="rupd">.*?</p>', re.S)


def strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", s).strip()


def page_ings(html):
    m = re.search(r'<ul class="ings">(.*?)</ul>', html, re.S)
    if not m:
        return []
    return [strip_tags(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S)]


def page_steps(html):
    m = re.search(r'<ol class="steps">(.*?)</ol>', html, re.S)
    if not m:
        return []
    return [strip_tags(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S)]


def git_dates():
    """First and last commit date of every recipe page, from the repo's own history."""
    out = subprocess.run(["git", "log", "--reverse", "--format=@%ct", "--name-only", "--", "r"],
                         cwd=str(ROOT), capture_output=True, text=True).stdout
    first, last, ts = {}, {}, None
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("@"):
            ts = int(line[1:])
            continue
        if line.startswith("r/") and line.endswith("/index.html"):
            first.setdefault(line, ts)
            last[line] = ts
    return first, last


def prep_html(b):
    """«قبل ما تبدأي»: الأدوات، وبعده الحاجات اللي فعلاً محتاجة وقت قبل الطبخ، وبعدهم الملاحظات.

    كل بند تحت «جهّزي بدري» فعل بيفتكر قبلها بوقت (نقع، تخمير، سلق مسبق). الملاحظات المنفية
    («العدس مش محتاج نقع») ليها عنوانها الخاص عشان ما تتناقضش مع العنوان.
    """
    if not b["tools"] and not b["prep"] and not b.get("notes") and not b.get("notes_plain"):
        return ""
    rows = []
    if b["tools"]:
        rows.append("      <li><b>هتحتاجي:</b> %s.</li>" % "، ".join(b["tools"]))
    for i, line in enumerate(b["prep"]):
        label = "<b>جهّزي بدري:</b> " if i == 0 else ""
        rows.append("      <li>%s%s</li>" % (label, line))
    # ملاحظة مكتوبة في السبيك بتتكتب زي ما هي (زي تحذير اللبن الخام) — من غير لافتة
    for line in b.get("notes_plain") or []:
        rows.append("      <li>%s</li>" % line)
    for i, line in enumerate(b.get("notes") or []):
        label = "<b>خد بالك:</b> " if i == 0 else ""
        rows.append("      <li>%s%s</li>" % (label, line))
    return ('\n  <section class="rc-block prep" id="prep">\n'
            '    <h2>قبل ما تبدأي</h2>\n'
            '    <ul class="guide-list">\n%s\n    </ul>\n'
            '  </section>\n' % "\n".join(rows))


def keep_html(b):
    rows = "\n".join("      <li>%s</li>" % x for x in b["keep"])
    return ('\n  <section class="rc-block keep" id="keep">\n'
            '    <h2>إزاي تحفظي الباقي</h2>\n'
            '    <ul class="keep-list">\n%s\n    </ul>\n'
            '  </section>\n' % rows)


def jumps_html(has_prep):
    links = []
    links.append('<a class="jump-main" href="#ingredients">المقادير</a>')
    links.append('<a href="#steps">الخطوات</a>')
    links.append('<a href="#recipe-tip">نصيحة المطبخ</a>')
    links.append('<a href="#keep">الحفظ</a>')
    return ('  <nav class="recipe-jumps" aria-label="التنقل داخل الوصفة">\n    %s\n  </nav>\n'
            % "\n    ".join(links))


def nav_style(html):
    """The page's own inline style block carries the chip look; keep it in step with the sticky bar.

    The chips scroll sideways on a phone instead of wrapping into two rows, and the two new sections
    get the same scroll offset as the old ones so an anchor does not land under the bar.
    """
    html = html.replace(".recipe-jumps{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0}",
                        ".recipe-jumps{display:flex;flex-wrap:nowrap;gap:7px;margin:12px auto 14px;"
                        "width:fit-content;max-width:100%;overflow-x:auto;scrollbar-width:none}")
    html = html.replace(".recipe-jumps a:nth-child(2)", ".recipe-jumps a.jump-main")
    html = re.sub(r"\.recipe-jumps a\{[^}]*\}",
                  lambda _m: ".recipe-jumps a{display:inline-flex;align-items:center;min-height:40px;"
                             "padding:3px 9px;border:1px solid #ca945a;border-radius:24px;"
                             "background:#fff4e2;color:#762a20;font-size:.8rem;font-weight:800;"
                             "flex:0 0 auto;white-space:nowrap}",
                  html, count=1)
    html = re.sub(r"#ingredients,#steps,#recipe-tip(?:,#prep,#keep)?\{scroll-margin-block-start:\d+px\}",
                  "#ingredients,#steps,#recipe-tip,#prep,#keep{scroll-margin-block-start:124px}",
                  html, count=1)
    return html


def schema(html, rec, published, modified):
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not m:
        return html, False
    try:
        d = json.loads(m.group(1))
    except Exception:
        return html, False
    graph = d.get("@graph")
    if not isinstance(graph, list):
        return html, False
    org = {"@type": "Organization", "@id": BASE + "#org", "name": "حلة وملح", "url": BASE,
           "logo": {"@type": "ImageObject", "url": BASE + "assets/img/icon-192.png",
                    "width": 192, "height": 192}}
    site = {"@type": "WebSite", "@id": BASE + "#website", "url": BASE, "name": "حلة وملح",
            "inLanguage": "ar",
            "publisher": {"@id": BASE + "#org"},
            "potentialAction": {"@type": "SearchAction",
                                "target": {"@type": "EntryPoint",
                                           "urlTemplate": BASE + "search/?q={search_term_string}"},
                                "query-input": "required name=search_term_string"}}
    have = {n.get("@type"): n for n in graph if isinstance(n, dict)}
    for node in (site, org):
        if node["@type"] not in have:
            graph.insert(0, node)
    for n in graph:
        if not isinstance(n, dict) or n.get("@type") != "Recipe":
            continue
        n["datePublished"] = published
        n["dateModified"] = modified
        if "نباتي" in (rec.get("tags") or []):
            n["suitableForDiet"] = "https://schema.org/VegetarianDiet"
        else:
            n.pop("suitableForDiet", None)
        if "author" not in n:
            n["author"] = {"@type": "Organization", "name": "حلة وملح", "url": BASE}
    d["@graph"] = graph
    body = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    return html[:m.start(1)] + "\n" + body + "\n" + html[m.end(1):], True


def main():
    dry = "--dry-run" in sys.argv
    only = None
    if "--only" in sys.argv:
        only = {x.strip() for x in sys.argv[sys.argv.index("--only") + 1].split(",") if x.strip()}
    recs = {r["id"]: r for r in guide.recipes()}
    first, _last = git_dates()
    today = datetime.date.today()
    modified = today.isoformat()
    changed = skipped = 0
    for page in sorted((ROOT / "r").glob("*/index.html")):
        rid = page.parent.name
        rec = recs.get(rid)
        if not rec or (only is not None and rid not in only):
            skipped += 1
            continue
        html = old = page.read_text(encoding="utf-8")
        b = guide.blocks(rec, page_ings(html), page_steps(html))
        # ملاحظة السبيك (زي تحذير اللبن الخام) لازم تفضل في الكارت لو الملف بيعيد بناءه
        _sp = ROOT / "specs" / ("spec_%s.json" % rid)
        if _sp.exists():
            try:
                _sn = (json.loads(_sp.read_text(encoding="utf-8"))[0].get("notes") or [])
                if _sn:
                    b["notes_plain"] = list(_sn)
            except Exception:
                pass
        prep = prep_html(b)
        keep = keep_html(b)

        html = PREP_RE.sub("", html)
        html = KEEP_RE.sub("", html)
        if prep:
            m = re.search(r'(\n?[ \t]*<div class="actions">.*?</div>\n)', html, re.S)
            if not m:
                print("no actions block:", rid)
                skipped += 1
                continue
            html = html[:m.end(1)] + prep + html[m.end(1):]
        m = re.search(r'(\n?[ \t]*<section class="tip" id="recipe-tip">.*?</section>\n)', html, re.S)
        if not m:
            print("no tip block:", rid)
            skipped += 1
            continue
        html = html[:m.end(1)] + keep + html[m.end(1):]

        html = JUMP_RE.sub(lambda _m: jumps_html(bool(prep)), html, count=1)

        # تاريخ النشر اللي على الصفحة هو الحقيقة: الجِت هنا shallow وكل الملفات أول كوميت
        # فيها 27 ديسمبر، فالطبع من الجِت بيمسح تواريخ النشر الحقيقية
        _m = re.search(r'"datePublished":"([^"]+)"', html)
        pub = first.get("r/%s/index.html" % rid)
        published = (_m.group(1) if _m else
                     (datetime.datetime.fromtimestamp(pub).date().isoformat() if pub else modified))
        stamp = "%d %s %d" % (today.day, AR_MONTHS[today.month - 1], today.year)
        rupd = '\n      <p class="rupd">آخر تحديث %s</p>' % stamp
        html = RUPD_RE.sub("", html)
        m = re.search(r'(<p class="rlead">.*?</p>)', html, re.S)
        if m:
            html = html[:m.end(1)] + rupd + html[m.end(1):]

        html = nav_style(html)
        html, ok = schema(html, rec, published, modified)
        if not ok:
            print("schema not updated:", rid)

        if html != old:
            changed += 1
            if not dry:
                page.write_text(html, encoding="utf-8")
    print("rx_recipe: %d page(s) updated%s, %d skipped" % (changed, " (dry run)" if dry else "", skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
