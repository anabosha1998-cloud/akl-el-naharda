#!/usr/bin/env python3
"""The keywords of a recipe page follow its actual section, not the one it used to be in.

When a dish moves section, its JSON-LD keywords kept the old cuisine («بط بالبرتقال، مصري، مصر»).
This rebuilds the cuisine words from the visible crumb label and the country in the lead line, and
leaves the dish name and the generic tail alone.

    python3 tools/fix_keywords_section.py [--dry-run]
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
_argv = sys.argv[1:]
CHILD = "--root" in _argv          # selftest بيشغّل الأداة على مجلد مؤقت: مابيعيدش الـselftest
if "--root" in _argv:
    ROOT = pathlib.Path(_argv[_argv.index("--root") + 1])
    sys.argv = [sys.argv[0]] + [a for i, a in enumerate(_argv) if a != "--root" and (i == 0 or _argv[i - 1] != "--root")]
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
CRUMB = re.compile(r'class="crumb"><a href="\.\./\.\./">[^<]*</a>\s*/\s*<a href="\.\./\.\./[a-z0-9\-]+/">([^<]+)</a>')
LEAD = re.compile(r'class="rlead">([^·<]+)·')
TAIL = ["وصفات بيتي", "مقادير", "خطوات"]
REGIONS = {"ليموزان", "صقلية", "نيس"}
# البلد بيتكتب من المطبخ نفسه (recipeCuisine)، مش من القسم: قسم زي «سناكس» أو «أكلات تراثية»
# مابيقولش بلد، فكانت الكلمة بتغيب أو القسم بيقف مكان المطبخ.
# مطبخ إقليمي (خليجي، شامي، آسيوي) مابيولّدش بلد: كلمة المطبخ كفاية
REGIONAL_CUISINES = {"خليجي", "شامي", "آسيوي"}
# الخرايط القديمة كانت بتولّد «بلد» للمطبخ الإقليمي؛ الكلمة دي بتتشال لو موجودة
LEGACY_REGIONAL = {"خليجي": "الخليج", "شامي": "الشام", "آسيوي": "آسيا"}
CUISINE_COUNTRY = {
    "مصري": "مصر", "حلو مصري": "مصر", "سعودي": "السعودية", "حلو سعودي": "السعودية",
    "لبناني": "لبنان", "حلو لبناني": "لبنان", "فرنسي": "فرنسا", "إيطالي": "إيطاليا",
    "عراقي": "العراق", "مغربي": "المغرب", "تركي": "تركيا", "سوري": "سوريا",
    "عماني": "عُمان", "إماراتي": "الإمارات", "قطري": "قطر", "كويتي": "الكويت",
    "بحريني": "البحرين", "يمني": "اليمن", "أردني": "الأردن", "فلسطيني": "فلسطين",
    "تونسي": "تونس", "جزائري": "الجزائر", "ليبي": "ليبيا", "سوداني": "السودان",
    "أمريكي": "أمريكا", "مكسيكي": "المكسيك", "بريطاني": "بريطانيا", "يوناني": "اليونان",
    "هندي": "الهند", "آسيوي": "آسيا", "إيراني": "إيران",
}
SECTION_COUNTRY = {"إماراتي": "الإمارات", "مصري": "مصر", "حلو مصري": "مصر", "لبناني": "لبنان", "فرنسي": "فرنسا",
                   "إيطالي": "إيطاليا", "عراقي": "العراق", "سعودي": "السعودية", "أكلات تراثية": "",
                   "سناكس": ""}
CUISINES = {"مصري", "مصر", "لبناني", "لبنان", "فرنسي", "فرنسا", "إيطالي", "إيطاليا", "عراقي",
            "العراق", "سعودي", "السعودية", "خليجي", "مغربي", "المغرب", "تركي", "سوري", "سوريا",
            "أكلات تراثية", "تراثي", "سناكس", "حلو مصري", "أكل مصري"}


def selftest():
    """صفحة سعودية الـlead بيبدأ بـ«حجازي»: الـlead مايتغيّرش بايت واحد، والكلمات تبقى سعودي/السعودية."""
    fixture = ('<p class="crumb"><a href="../../">الرئيسية</a> / <a href="../../saudi/">سعودي</a> / زربيان</p>\n'
               '<p class="rlead">حجازي · متوسط · 12 مكوّن</p>\n'
               '<h1>زربيان</h1>\n'
               '<script type="application/ld+json">{"@context":"https://schema.org","@graph":['
               '{"@type":"Recipe","recipeCuisine":"سعودي","keywords":"زربيان، مصري، مصر، وصفات بيتي، مقادير، خطوات"}]}</script>')
    tmp = pathlib.Path("/tmp/kwfix-selftest")
    if tmp.exists():
        import shutil; shutil.rmtree(tmp)
    page = tmp / "r" / "zurbian" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text(fixture, encoding="utf-8")
    import subprocess
    subprocess.run([sys.executable, __file__, "--root", str(tmp)], capture_output=True, text=True)
    after = page.read_text(encoding="utf-8")
    lead_before = LEAD.search(fixture).group(0)
    lead_after = LEAD.search(after).group(0) if LEAD.search(after) else ""
    kw = re.search(r'"keywords":"([^"]*)"', after)
    kw = kw.group(1) if kw else ""
    # الليد مايتغيّرش، والكلمة الغلط تطلع، وكلمة المطبخ وبلده يدخلوا من recipeCuisine.
    # «حجازي» مش مطلوبة: المنطقة بتفضل لو كانت موجودة، بس الأداة مش بتضيفها من الليد.
    ok = (lead_before == lead_after and "مصري" not in kw
          and "سعودي" in kw and "السعودية" in kw)
    if not ok:
        print("FAIL selftest: lead changed or keywords wrong — lead %r -> %r, keywords %r"
              % (lead_before, lead_after, kw))
    else:
        print("selftest: a «حجازي» lead stays byte-identical and the keywords carry سعودي/السعودية")
    return ok


def main():
    dry = "--dry-run" in sys.argv
    fixed = []
    for page in sorted(ROOT.glob("r/*/index.html")):
        txt = page.read_text(encoding="utf-8")
        c = CRUMB.search(txt)
        if not c:
            continue
        section = c.group(1).strip()
        lead = LEAD.search(txt)
        # the country comes from the section, never from the old lead line
        # البلد من القسم بس. أول كلمة في الـlead ممكن تكون منطقة (حجازي، نجد، جازان)
        # ولو خدناها بلد هنفلطح المنطقة لبلد — وده كان بيضيّع المحتوى الظاهر.
        # البلد من المطبخ؛ القسم مش مطبخ، فمابيدّيش بلد
        cuisine_pre = ""
        _m = re.search(r'"recipeCuisine":"([^"]*)"', txt)
        if _m:
            cuisine_pre = _m.group(1).strip()
        country = CUISINE_COUNTRY.get(cuisine_pre) or SECTION_COUNTRY.get(section, "")
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", txt, re.S)
        if not h1:
            continue
        dish = re.sub(r"<[^>]+>", "", h1.group(1)).strip()

        def fix(mm):
            try:
                data = json.loads(mm.group(2))
            except Exception:
                return mm.group(0)
            graph = data.get("@graph")
            if not isinstance(graph, list):
                return mm.group(0)
            # the cuisine keyword comes from the page's own recipeCuisine, so the two cannot disagree
            cuisine = ""
            for node in graph:
                types = node.get("@type")
                types = types if isinstance(types, list) else [types]
                if "Recipe" in types and isinstance(node.get("recipeCuisine"), str):
                    cuisine = node["recipeCuisine"].strip()
                    break
            changed = False
            for node in graph:
                kw = node.get("keywords")
                if not isinstance(kw, str):
                    continue
                words = [w.strip() for w in kw.split("،") if w.strip()]
                kept = []
                stale = LEGACY_REGIONAL.get(cuisine, "")
                for w in words:
                    if w in CUISINES or w in TAIL or w == dish or w in kept or w in dish:
                        continue
                    if stale and w == stale:
                        continue
                    kept.append(w)
                head = [dish] + ([section] if section else []) + ([cuisine] if cuisine and cuisine != section else [])
                if country and country not in head:
                    head.append(country)
                region = lead.group(1).strip() if lead else ""
                if region in REGIONS and region not in head:
                    head.append(region)  # a named region (ليموزان، صقلية، نيس), never a lead label
                want = head + TAIL
                for w in kept:
                    if w not in want:
                        want.append(w)
                new = "، ".join(want)
                if new != kw:
                    node["keywords"] = new
                    changed = True
            if not changed:
                return mm.group(0)
            fixed.append((str(page.relative_to(ROOT)), section, country))
            return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)

        new = LD.sub(fix, txt)
        if new != txt and not dry:
            page.write_text(new, encoding="utf-8")
    print("keywords: %d page(s) re-cuisined%s" % (len(fixed), " (dry run)" if dry else ""))
    for name, section, country in fixed[:10]:
        print("   %s -> %s / %s" % (name, section, country))
    return 0


if __name__ == "__main__":
    ok = True if CHILD else selftest()
    rc = main()
    sys.exit(0 if (ok and rc == 0) else 1)
