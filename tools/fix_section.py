#!/usr/bin/env python3
"""recipeCuisine من منطقة الليد، والليد مايتلمسش.

الصفحة بتحكي منطقتها في أول حقل من الليد (نجدي، حجازي، جازاني، عماني، منسف أردني...). والداتا
المنظمة لازم تقول نفس المطبخ. الأداة دي بتقرا الليد وبتصلّح recipeCuisine بس: مابتكتبش الليد،
ومابتغيّرش القسم، ومابتلمسش الكلمات المفتاحية — دول عند tools/fix_keywords_section.py.

    python3 tools/fix_section.py [--dry-run]
    python3 tools/fix_section.py --selftest
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "assets/data.js"
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
LEAD = re.compile(r'class="rlead">([^<]*)<')

# المنطقة (أو البلد) زي ما بتظهر في أول حقل من الليد -> المطبخ اللي بيتكتب في recipeCuisine
REGION_CUISINE = {
    # السعودية ومناطقها
    "السعودية": "سعودي", "سعودي": "سعودي", "نجد": "سعودي", "نجدي": "سعودي", "قصيم": "سعودي",
    "حجازي": "سعودي", "حجاز": "سعودي", "الحجاز": "سعودي", "جازان": "سعودي", "جازاني": "سعودي", "نجران": "سعودي",
    "نجراني": "سعودي", "جنوبي": "سعودي", "تهامة": "سعودي", "عسير": "سعودي", "عسيري": "سعودي",
    "باحة": "سعودي", "باحي": "سعودي", "حائل": "سعودي", "شرقي": "سعودي", "شمالي": "سعودي",
    "شرق السعودية": "سعودي", "غرب السعودية": "سعودي", "شمال السعودية": "سعودي", "جنوب السعودية": "سعودي",
    # الخليج والعالم العربي
    "عماني": "عماني", "عمان": "عماني", "إماراتي": "إماراتي", "قطري": "قطري", "كويتي": "كويتي",
    "بحريني": "بحريني", "خليجي": "خليجي", "الخليج": "خليجي", "يمني": "يمني", "أردني": "أردني", "فلسطيني": "فلسطيني",
    "سوري": "سوري", "شامي": "شامي", "لبناني": "لبناني", "لبنان": "لبناني", "عراقي": "عراقي",
    "العراق": "عراقي", "مصري": "مصري", "مصر": "مصري", "الصعيد": "مصري", "الصعيد وأسوان": "مصري",
    "أسوان": "مصري", "النوبة": "مصري", "صعيدي": "مصري", "الصعيد": "مصري",
    "إسكندراني": "مصري", "دمياط": "مصري", "سيناء": "مصري", "حلو سعودي": "سعودي", "حلو مصري": "مصري", "أكل مصري": "مصري",
    "مغربي": "مغربي", "المغرب": "مغربي", "تونسي": "تونسي", "جزائري": "جزائري", "ليبي": "ليبي",
    "تركي": "تركي", "تركيا": "تركي", "إيراني": "إيراني",
    # أوروبا وأمريكا
    "فرنسي": "فرنسي", "فرنسا": "فرنسي", "ليموزان": "فرنسي", "نيس": "فرنسي",
    "إيطالي": "إيطالي", "إيطاليا": "إيطالي", "صقلية": "إيطالي",
    "أمريكي": "أمريكي", "مكسيكي": "مكسيكي", "بريطاني": "بريطاني", "يوناني": "يوناني",
    "هندي": "هندي", "آسيوي": "آسيوي",
}
# أقسام بتسمّي فئة مش مطبخ؛ لو الليد مافيهوش منطقة معروفة، الصفحة بتتساب زي ما هي
NO_CUISINE = {"سناكس", "أكلات تراثية", "تراثي", "حلو", "حلويات"}
DIFFS = {"سهل", "متوسط", "صعب"}


def recipes():
    txt = DATA.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, _ = json.JSONDecoder().raw_decode(txt[start:])
    return {r["id"]: r for r in arr}


def lead_region(text):
    """أول حقل في الليد، بعد استبعاد الصعوبة لو الليد بيبدأ بيها."""
    m = LEAD.search(text)
    if not m:
        return ""
    parts = [p.strip() for p in m.group(1).split("·")]
    for p in parts:
        if p and p not in DIFFS:
            return p
    return ""


def fix_text(text, rid, known):
    """بيرجّع (النص الجديد، اسم المطبخ، اتغيّر ولا لأ) — الليد مايتغيّرش هنا أبدًا."""
    region = lead_region(text)
    cuisine = REGION_CUISINE.get(region)
    if not cuisine:
        if region and region not in NO_CUISINE:
            return text, "", False, "region %r has no cuisine in the map" % region
        return text, "", False, ""
    changed = False

    def fixld(mm):
        nonlocal changed
        try:
            data = json.loads(mm.group(2))
        except Exception:
            return mm.group(0)
        graph = data.get("@graph")
        if not isinstance(graph, list):
            return mm.group(0)
        for node in graph:
            types = node.get("@type")
            types = types if isinstance(types, list) else [types]
            cur = node.get("recipeCuisine")
            # بنصلّح بس اللي الداتا فيه فئة مش مطبخ (أكلات تراثية/سناكس) — مش بنعيد تسمية مطبخ قايم
            if "Recipe" in types and cur in NO_CUISINE and cur != cuisine:
                node["recipeCuisine"] = cuisine
                changed = True
        if not changed:
            return mm.group(0)
        return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)

    new = LD.sub(fixld, text, count=1)
    return new, cuisine, changed, ""


def main():
    dry = "--dry-run" in sys.argv
    known = recipes()
    fixed = same = 0
    for page in sorted(ROOT.glob("r/*/index.html")):
        rid = page.parent.name
        text = page.read_text(encoding="utf-8")
        new, cuisine, changed, note = fix_text(text, rid, known)
        if note:
            print("   ! %s %s" % (rid, note))
        if changed:
            if not dry:
                page.write_text(new, encoding="utf-8")
            print("   %s recipeCuisine -> %s" % (rid, cuisine))
            fixed += 1
        else:
            same += 1
    print("section: %d page(s) brought into line, %d already right%s"
          % (fixed, same, " (dry run)" if dry else ""))


def selftest():
    """الليد بيتسيب زي ما هو، وrecipeCuisine بيتكتب من المنطقة، والأقسام الفئوية ماتتلمسش."""
    bad = []
    fixture = ('<p class="rlead">حجازي · متوسط · 12 مكوّن</p>'
               '<script type="application/ld+json">{"@graph":[{"@type":"Recipe",'
               '"recipeCuisine":"أكلات تراثية","keywords":"زربيان"}]}</script>')
    new, cuisine, changed, _ = fix_text(fixture, "zurbian", {})
    if not changed or cuisine != "سعودي":
        bad.append("حجازي did not become سعودي (got %r, changed=%s)" % (cuisine, changed))
    if '<p class="rlead">حجازي · متوسط · 12 مكوّن</p>' not in new:
        bad.append("the lead was touched")
    if '"recipeCuisine":"سعودي"' not in new:
        bad.append("recipeCuisine was not written")
    cat = '<p class="rlead">أكلات تراثية · متوسط · 9 مكوّنات</p><script type="application/ld+json">{"@graph":[]}</script>'
    _, c2, ch2, _ = fix_text(cat, "harees", {})
    if ch2:
        bad.append("a category lead was rewritten")
    dessert = ('<p class="rlead">مصري · سهل · 7 مكوّنات</p>'
               '<script type="application/ld+json">{"@graph":[{"@type":"Recipe","recipeCuisine":"حلو مصري"}]}</script>')
    _, c4, ch4, _ = fix_text(dessert, "basbousa", {})
    if ch4:
        bad.append("a real cuisine label was renamed (%r)" % c4)
    heritage = ('<p class="rlead">أردني · متوسط · 12 مكوّن</p>'
                '<script type="application/ld+json">{"@graph":[{"@type":"Recipe","recipeCuisine":"أكلات تراثية"}]}</script>')
    _, c3, ch3, _ = fix_text(heritage, "mansaf", {})
    if not ch3 or c3 != "أردني":
        bad.append("أردني did not become أردني in recipeCuisine (got %r)" % c3)
    for b in bad:
        print("FAIL section selftest: %s" % b)
    if not bad:
        print("section selftest: recipeCuisine follows the lead's region and the lead is never touched")
    return not bad


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    main()
