import json, re, pathlib, html, sys, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rest as _restmod
import meta as _metamod
import guide as _guidemod
import rx_recipe as _rxmod
ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL = (ROOT / "r/duqqa/index.html").read_text()
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
# البلد في كلمات الوصفة بيجي من قسم الوصفة نفسها، مش من قيمة ثابتة
# cuisine -> (الصفة اللي بتتكتب في keywords، البلد)
CUISINE_COUNTRY = {"أردني": ("أردني", "الأردن"), "فلسطيني": ("فلسطيني", "فلسطين"),
                   "سوري": ("سوري", "سوريا"), "يمني": ("يمني", "اليمن"),
                   "كويتي": ("كويتي", "الكويت"), "قطري": ("قطري", "قطر"),
                   "بحريني": ("بحريني", "البحرين"), "عماني": ("عماني", "عُمان"),
                   "سوداني": ("سوداني", "السودان"), "مغربي": ("مغربي", "المغرب"),
                   "تونسي": ("تونسي", "تونس"), "جزائري": ("جزائري", "الجزائر"),
                   "تركي": ("تركي", "تركيا"),
                   "مصري": ("مصري", "مصر"), "حلو مصري": ("حلو مصري", "مصر"),
                   "لبناني": ("لبناني", "لبنان"), "فرنسي": ("فرنسي", "فرنسا"),
                   "إيطالي": ("إيطالي", "إيطاليا"), "عراقي": ("عراقي", "العراق"),
                   "سعودي": ("سعودي", "السعودية"), "حلو سعودي": ("حلو سعودي", "السعودية"),
                   "أكلات تراثية": ("", ""), "سناكس": ("", "")}


def _keywords(rec, cuisine=None):
    """كلمات الوصفة: الاسم، صفة القسم، البلد، ثم المناطق والحشو — من غير تكرار.

    البلد بيجي من قسم الوصفة نفسها، فصفحة سعودية مايطلعش منها «مصري» أبداً.
    """
    _c = cuisine or rec["cname"]
    adj, country = CUISINE_COUNTRY.get(_c, (_c, ""))
    region = rec.get("region") or ""
    # «مصري» على قسم «حلو مصري» مش منطقة، والبلد والصفة بيغطّوها أصلاً
    if region and (region in adj or region in country or region in (rec.get("t") or "")):
        region = ""
    words = [rec["t"], adj, country, "وصفات بيتي", "مقادير", "خطوات", region]
    return "، ".join(dict.fromkeys([w for w in words if w]))
# refuse to build a dish the site already has, before anything is written
import subprocess
if subprocess.run([sys.executable, str(ROOT / "tools/collide.py")] + sys.argv[1:]).returncode != 0:
    sys.exit("collide: nothing written")
R = json.loads(pathlib.Path(sys.argv[1]).read_text())
for _r in R: _r["ings"] = [tuple(x) for x in _r["ings"]]
PROOF = "--proof" in sys.argv
# الحراسة الافتراضية: إعادة توليد بتغيّر نص القارئ بترفض الصفحة، والسماح محتاج علم صريح
ACCEPT = "--accept-text-change" in sys.argv


def _reader(html):
    """اللي القارئ بيشوفه: نص الصفحة بعد شيل السكربتات والاستايل، ووصف الميتا."""
    metas = re.findall(r'<meta (?:name|property)="(?:description|og:title|og:description|'
                       r'twitter:title|twitter:description)" content="([^"]*)"', html)
    h = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
    h = re.sub(r'<style.*?</style>', ' ', h, flags=re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)).strip(), metas
def ings_html(ings):
    out = []
    for q, n, sub in ings:
        s = '<li><span class="ing-q"><bdi>%s</bdi></span> <span class="ing-n">%s</span>' % (q, n)
        if sub:
            s += '<em class="ing-sub">%s</em>' % sub
        out.append(s + "</li>")
    return "\n".join(out)


def serve_txt(serves):
    """«6 أفراد» for a people count, or the source's own text yield («20 قطعة», «12–14 فطير»)."""
    return ("%d %s" % (serves, _metamod.wanted(serves, "فرد"))) if isinstance(serves, int) else str(serves)


def serve_phrase(serves):
    """العدد في الوصف: اتنين بتبقى «فردين» من غير رقم، والباقي رقم + الكلمة."""
    return "فردين" if serves == 2 else serve_txt(serves)


def serve_chip(serves):
    """Number and unit as the page's fact chip shows them."""
    if isinstance(serves, int):
        return serves, _metamod.wanted(serves, "فرد")
    parts = str(serves).split(None, 1)
    return parts[0], (parts[1] if len(parts) > 1 else "")


def steps_html(steps):
    return "\n".join('      <li id="step-%d">%s</li>' % (i + 1, s) for i, s in enumerate(steps))


def rcard(rid, title, time, serves, cname, color="#D7442B"):
    return ('<a class="rcard" href="../r/%s/" style="--c:%s">\n'
            '  <span class="rcard-emoji" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 18h28a14 14 0 0 1-28 0Zm8-5q-2-3 0-7m6 7q-2-3 0-8m6 8q-2-3 0-7m-14 25h16" stroke-linecap="round" stroke-linejoin="round"/></svg></span>\n'
            '  <span class="rcard-body">\n'
            '    <b class="rcard-title">%s</b>\n'
            '    <span class="rcard-meta">\n'
            '      <span>%d دقيقة</span>\n      <span>الكمية: %s</span>\n%s'
            '    </span>\n    <span class="rcard-cuis">%s</span>\n  </span>\n'
            '  <button class="fav-btn" data-fav="%s" aria-label="أضيفي للمفضلة" type="button">♡</button>\n</a>' %
            (rid, color, title, time, serve_txt(serves),
             ('      <span>%s</span>\n' % _restmod.card_rest_text(rid)) if _restmod.card_rest_text(rid) else "",
             cname, rid))


def page(rec, related):
    rid = rec["id"]
    rec["ings"] = [t if len(t) == 3 else (t[0], t[1], None) for t in rec["ings"]]
    n_ing = len(rec["ings"])
    _cnt, _adj = _metamod.count_phrase(n_ing)
    # سطر الراحة جزء من الوقت الحقيقي، والوصف بيقوله: «90 دقيقة + ساعة في التتبيلة، 4 أفراد»
    _rest = _restmod.card_rest_text(rid)
    desc = "%s بالمقادير والخطوات: %s%s، %s. %s %s." % (
        rec["t"], _metamod.phrase(rec["time"], 'دقيقة'), (" " + _rest) if _rest else "",
        serve_phrase(rec["serves"]), _cnt, _adj)
    url = BASE + "r/%s/" % rid
    img = BASE + "assets/og/%s.jpg" % rid

    # تاريخ النشر الحقيقي مش في الجِت (أول كوميت لكل صفحة 27 ديسمبر)، فبنقراه من الصفحة
    # اللي بنعيد توليدها ونحافظ عليه — ومنه بنكتب سطر «آخر تحديث» اللي القارئ بيشوفه
    _prev = None
    _cuisine = rec["cname"]
    _rupd = ""
    _page = (pathlib.Path("/tmp/proof") / rid / "index.html") if PROOF else (ROOT / "r" / rid / "index.html")
    if _page.exists():
        _old_html = _page.read_text(encoding="utf-8")
        _m = re.search(r'"datePublished":"([^"]+)"', _old_html)
        _prev = _m.group(1) if _m else None
        # سطر «آخر تحديث» هو آخر تعديل، مش تاريخ النشر: بناخده من الصفحة زي ما هو
        # المطبخ اللي على الصفحة هو الحقيقة: صفحات «أكلات تراثية» بتقول مطبخها الحقيقي (أردني، فلسطيني)
        _m = re.search(r'"recipeCuisine":"([^"]+)"', _old_html)
        if _m:
            _cuisine = _m.group(1)
        _m = re.search(r'<p class="rupd">([^<]*)</p>', _old_html)
        if _m:
            _rupd = '<p class="rupd">%s</p>\n      ' % _m.group(1)

    d = TPL
    # own identity for every generated page: canonical, og:url and og:image
    d = d.replace(BASE + "r/duqqa/", url).replace(BASE + "r/koshari/", url)
    d = d.replace("assets/og/duqqa.jpg", "assets/og/%s.jpg" % rid).replace("assets/og/koshari.jpg", "assets/og/%s.jpg" % rid)
    d = re.sub(r"<title>[^<]*</title>", "<title>%s — حلة وملح</title>" % rec["t"], d, count=1)
    d = re.sub(r'(<meta name="description" content=")[^"]+(")', lambda m: m.group(1) + desc + m.group(2), d, count=1)
    d = d.replace(BASE + "r/koshari/", url)
    d = d.replace(BASE + "assets/og/koshari.jpg", img)
    d = re.sub(r'(<meta property="og:title" content=")[^"]+(")',
               lambda m: m.group(1) + rec["t"] + " — حلة وملح" + m.group(2), d, count=1)
    _ogd = "%d دقيقة · %s. المقادير والخطوات كاملة." % (rec["time"], serve_txt(rec["serves"]))
    d = re.sub(r'(<meta property="og:description" content=")[^"]+(")',
               lambda m: m.group(1) + _ogd + m.group(2), d, count=1)
    # تويتر بيطابق og بالحرف (البوابة بتفحص الاتنين)، فبنكتبه هنا بدل ما نستنى fix_twitter
    d = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")',
               lambda m: m.group(1) + rec["t"] + " — حلة وملح" + m.group(2), d, count=1)
    d = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")',
               lambda m: m.group(1) + _ogd + m.group(2), d, count=1)

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Recipe", "@id": url + "#recipe", "name": rec["t"], "url": url,
             "mainEntityOfPage": {"@type": "WebPage", "@id": url}, "inLanguage": "ar",
             "description": desc, "image": [img],
             "author": {"@type": "Organization", "name": "حلة وملح", "url": BASE},
             "publisher": {"@type": "Organization", "@id": BASE + "#org", "name": "حلة وملح", "url": BASE,
                           "logo": {"@type": "ImageObject", "url": BASE + "assets/img/icon-192.png",
                                    "width": 192, "height": 192}},
             "recipeCuisine": _cuisine,
             "keywords": _keywords(rec, _cuisine),
             "recipeYield": str(rec["serves"]),
             "recipeIngredient": ["%s %s%s" % (q, n, (" (%s)" % sub) if sub else "") for q, n, sub in rec["ings"]],
             "recipeInstructions": [{"@type": "HowToStep", "position": i + 1, "text": s}
                                   for i, s in enumerate(rec["steps"])],
             # الوقت الكلي = وقت الشغل + فترة الانتظار (الحد الأدنى لو الخطوة بتقول مدى)،
             # عشان الصفحة اللي عليها سطر راحة يبقى ليها totalTime مسنود مش ناقص
             "totalTime": "PT%dM" % _restmod.total_minutes(rec["id"], rec["time"]),
             "subjectOf": {"@type": "CreativeWork", "name": "نصيحة المطبخ", "text": rec["tip"]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": BASE},
                {"@type": "ListItem", "position": 2, "name": rec["cname"], "item": BASE + rec["cpage"] + "/"},
                {"@type": "ListItem", "position": 3, "name": rec["t"], "item": url}]},
        ]}
    if _prev:
        ld["@graph"][0]["datePublished"] = _prev

    d = re.sub(r'<script type="application/ld\+json">.*?</script>',
               '<script type="application/ld+json">\n' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")) + '\n</script>',
               d, count=1, flags=re.S)

    about = ('<p class="rabout">%s</p>' % rec["about"]) if rec.get("about") else ""
    main = '''<main id="main" class="recipe-page">
<article class="recipe" style="--c:%s">
  <p class="crumb"><a href="../../">الرئيسية</a> / <a href="../../%s/">%s</a> / %s</p>
  <header class="rhead">
    <div>
      <h1>%s</h1>
      <p class="rlead">%s · %s · %d %s</p>
      %s%s
    </div>
  </header>
  <ul class="facts">
    <li><b><bdi>%d</bdi></b><span>دقيقة</span></li>
    <li><b><bdi>%s</bdi></b><span>%s</span></li>
    <li><b><bdi>%d</bdi></b><span>%s</span></li>
  </ul>
%s  <nav class="recipe-jumps" aria-label="التنقل داخل الوصفة">
    <a href="#ingredients">المقادير</a>
    <a href="#steps">الخطوات</a>
    <a href="#recipe-tip">نصيحة المطبخ</a>
  </nav>
  <div class="actions">
    <button class="btn btn-primary" type="button" data-shoplist="%s">قائمة مشتريات</button>
    <button class="btn btn-ghost" type="button" data-fav="%s">♡ المفضلة</button>
    <button class="btn btn-ghost" type="button" data-share="%s">مشاركة</button>
  </div>
  <section class="rc-block" id="ingredients">
    <h2>المقادير <small>(%s)</small></h2>
    <ul class="ings">
%s
    </ul>
  </section>
  <section class="rc-block" id="steps">
    <h2>الخطوات</h2>
    <ol class="steps">
%s
    </ol>
  </section>
  <section class="tip" id="recipe-tip"><h2>نصيحة المطبخ</h2><p>%s</p></section>
  <section class="share-row">
    <span>ابعتيها لحد:</span>
    <button class="btn btn-wa" type="button" data-share-wa="%s">واتساب</button>
    <button class="btn btn-fb" type="button" data-share-fb="%s">فيسبوك</button>
  </section>
  <aside class="ad-slot" data-ad="recipe">
  <span class="ad-label">مساحة إعلانية</span>
  <span class="ad-text">مكان جاهز لإعلان مناسب لمطبخ البيت</span>
  <a href="../../advertise/">إعلن عندنا</a>
</aside>
  <section class="rc-block related">
    <h2>جرّبي كمان</h2>
    <div class="rlist">
%s
    </div>
  </section>
</article>
</main>''' % (rec["color"], rec["cpage"], rec["cname"], rec["t"], rec["t"], rec["region"], rec["diff"], n_ing,
               _metamod.wanted(n_ing, 'مكوّن'), _rupd, about,
               rec["time"], serve_chip(rec["serves"])[0], serve_chip(rec["serves"])[1], n_ing,
               _metamod.wanted(n_ing, 'مكوّن'),
               ('  <p class="rest-line">%s</p>\n' % _rest) if _rest else "",
               rid, rid, rid, serve_phrase(rec["serves"]), ings_html(rec["ings"]), steps_html(rec["steps"]),
               rec["tip"], rid, rid, "\n".join(related))

    d = re.sub(r'<main id="main".*?</main>', lambda m: main, d, count=1, flags=re.S)

    # الكارتين اللي الصفحة لازم تحملهم: «قبل ما تبدأي» و«إزاي تحفظي الباقي»، بنفس الدوال اللي
    # rx_recipe بيكتبهم بيها (نفس المدخلات من الصفحة نفسها، ونفس الماركب). من غيرهم أي إعادة
    # توليد بتمسح كارت الحفظ وترجّع نص خطوات أقدم.
    _b = _guidemod.blocks(rec, _rxmod.page_ings(d), _rxmod.page_steps(d))
    # ملاحظة مكتوبة في السبيك (زي تحذير اللبن الخام) بتتكتب في الكارت قبل الملاحظات المشتقة
    if rec.get("notes"):
        _b["notes_plain"] = list(rec["notes"])
    _prep = _rxmod.prep_html(_b)
    _keep = _rxmod.keep_html(_b)
    if _prep:
        _m = re.search(r'(\n?[ \t]*<div class="actions">.*?</div>\n)', d, re.S)
        if _m:
            d = d[:_m.end(1)] + _prep + d[_m.end(1):]
    _m = re.search(r'(\n?[ \t]*<section class="tip" id="recipe-tip">.*?</section>\n)', d, re.S)
    if _m:
        d = d[:_m.end(1)] + _keep + d[_m.end(1):]
    d = _rxmod.JUMP_RE.sub(lambda _x: _rxmod.jumps_html(bool(_prep)), d, count=1)

    out = (pathlib.Path("/tmp/proof")/rid/"index.html") if PROOF else (ROOT / "r" / rid / "index.html")
    if not PROOF and not ACCEPT and out.exists():
        _old, _new = _reader(out.read_text(encoding="utf-8")), _reader(d)
        if _old != _new:
            _what = []
            if _old[0] != _new[0]:
                _what.append("نص القارئ")
            if _old[1] != _new[1]:
                _what.append("وصف الميتا")
            print("guard: %s مرفوضة — %s هيتغيّر. للمراجعة: --proof، وللسماح: --accept-text-change"
                  % (rid, " و".join(_what)))
            return None, desc
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(d)
    return out, desc


def related_for(rec, pool, by_id=None):
    # اختيار محرّر في السبيك بيكسب: الصفحة اللي ليها كروت مختارة بتفضل زي ما هي
    _want = [i for i in (rec.get("related") or []) if i and i != rec["id"]]
    if _want and by_id:
        picks = [by_id[i] for i in _want if i in by_id][:3]
    else:
        picks = [p for p in pool if p["id"] != rec["id"]][:3]
    cards = [rcard(p["id"], p["t"], p["time"], p["serves"], p["cname"], p.get("color", "#D7442B")) for p in picks]
    # a recipe page sits at r/<id>/, one level deeper than a hub
    return [c.replace('href="../r/', 'href="../../r/') for c in cards]


# existing recipes for related cards + data.js update
s = (ROOT / "assets/data.js").read_text()
a = s.index("[", s.index("window.RECIPES"))
depth = 0
for k in range(a, len(s)):
    if s[k] == "[":
        depth += 1
    elif s[k] == "]":
        depth -= 1
        if depth == 0:
            end = k + 1
            break
existing = json.loads(s[a:end])
by_id = {r["id"]: r for r in existing}

new_objs = []
import importlib.util as _iu
_spec = _iu.spec_from_file_location("relate", ROOT / "tools/relate.py")
_rel = _iu.module_from_spec(_spec); _spec.loader.exec_module(_rel)
refused = 0
for rec in R:
    pool = _rel.pick(rec, by_id, existing)
    out, desc = page(rec, related_for(rec, pool, by_id))
    if out is None:
        refused += 1
        continue
    print("wrote", out, len(desc))
    new_objs.append({"id": rec["id"], "t": rec["t"], "c": rec["cpage"], "cname": rec["cname"], "slug": rec["cpage"],
                     "color": rec["color"], "e": "🍛", "time": rec["time"], "serves": rec["serves"],
                     "diff": rec["diff"], "tags": rec["tags"],
                     "ingTags": rec["ingTags"], "ings": [("%s %s" % (q, n)).strip() for q, n, _ in rec["ings"]],
                     "steps": rec["steps"], "tip": rec.get("tip", "")})

if refused:
    sys.exit("guard: %d page(s) refused — no reader text was changed; the site is untouched for them" % refused)

if not PROOF:
    have = {e["id"] for e in existing}
    merged = existing + [o for o in new_objs if o["id"] not in have]
    if len(merged) > len(existing):
        s2 = s[:a] + json.dumps(merged, ensure_ascii=False, separators=(",", ":")) + s[end:]
        (ROOT / "assets/data.js").write_text(s2)
        print("data.js recipes:", len(merged))
    else:
        print("data.js already has batch")

    # hub cards, ItemList and counters: run /tmp/hubsync.py after this script
    # sitemap
    sm = ROOT / "sitemap.xml"
    x = sm.read_text()
    add = "".join('<url><loc>%sr/%s/</loc><lastmod>2026-12-10</lastmod></url>\n' % (BASE, r["id"])
                  for r in R if "%sr/%s/" % (BASE, r["id"]) not in x)
    if add:
        x = x.replace("</urlset>", add + "</urlset>")
        sm.write_text(x)
        print("sitemap urls:", add.count("<url>"))

else:
    print("proof mode: site untouched")
