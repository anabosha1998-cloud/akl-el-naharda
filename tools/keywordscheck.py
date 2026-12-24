#!/usr/bin/env python3
"""كلمات الوصفة في البيانات المهيكلة لازم تطابق قسم الصفحة، مش قسم تاني.

الصفحة السعودية اللي كلماتها فيها «مصري» بتقول لمحرّك البحث حاجة والسطر المرئي بيقول حاجة تانية.

الفحص بيقارن كل كلمة بلد في keywords (الصفة والاسم، «مصري» و«مصر» الاتنين) ببلد الصفحة نفسه
اللي جاي من recipeCuisine، وبيفشل لو فيه بلد تاني. وفيه self-test: صفحة سعودية مزروعة فيها
«مصري» لازم تفشل، وصفحة سعودية نضيفة لازم تعدّي — عشان الفحص يثبت إنه بيمسك العيب اللي اتعمل عشانه.

    python3 tools/keywordscheck.py
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

# cuisine (زي ما بتظهر في recipeCuisine) -> البلد اللي بتعنيه
CUISINE_COUNTRY = {
    "مصري": "مصر", "حلو مصري": "مصر",
    "سعودي": "السعودية", "حلو سعودي": "السعودية",
    "لبناني": "لبنان", "حلو لبناني": "لبنان",
    "فرنسي": "فرنسا", "إيطالي": "إيطاليا", "عراقي": "العراق",
    "مغربي": "المغرب", "تركي": "تركيا", "سوري": "سوريا",
    "هندي": "الهند", "باكستاني": "باكستان", "يمني": "اليمن",
    "إماراتي": "الإمارات", "كويتي": "الكويت", "قطري": "قطر",
    "بحريني": "البحرين", "عماني": "عمان", "أردني": "الأردن",
    "فلسطيني": "فلسطين", "تونسي": "تونس", "جزائري": "الجزائر",
    "سوداني": "السودان", "يوناني": "اليونان", "إسباني": "إسبانيا",
    "أمريكي": "أمريكا", "مكسيكي": "المكسيك", "صيني": "الصين",
    "ياباني": "اليابان", "تايلاندي": "تايلاند", "كوري": "كوريا",
}

# كل كلمة في keywords بتدل على بلد: الصفة والاسم الاتنين.
# «خليجي» مش هنا لأنه إقليم مش بلد — صفحة سعودية بخليجي مش كدب.
MARKER = {}
for _adj, _country in CUISINE_COUNTRY.items():
    MARKER[_adj] = _country
    MARKER[_country] = _country
MARKER.update({"مصر": "مصر", "السعودية": "السعودية", "لبنان": "لبنان", "فرنسا": "فرنسا",
               "إيطاليا": "إيطاليا", "العراق": "العراق", "المغرب": "المغرب", "تركيا": "تركيا",
               "سوريا": "سوريا", "الهند": "الهند", "باكستان": "باكستان", "اليمن": "اليمن",
               "الإمارات": "الإمارات", "الكويت": "الكويت", "قطر": "قطر", "البحرين": "البحرين",
               "عمان": "عمان", "الأردن": "الأردن", "فلسطين": "فلسطين", "تونس": "تونس",
               "الجزائر": "الجزائر", "السودان": "السودان", "اليونان": "اليونان",
               "إسبانيا": "إسبانيا", "أمريكا": "أمريكا", "المكسيك": "المكسيك", "الصين": "الصين",
               "اليابان": "اليابان", "تايلاند": "تايلاند", "كوريا": "كوريا"})


def wrong_keywords(recipe):
    """كلمات البلد الغلط في وصفة واحدة: اللي بتدل على بلد غير بلد الصفحة."""
    cuisine = (recipe.get("recipeCuisine") or "").strip()
    want = CUISINE_COUNTRY.get(cuisine)
    if not want:
        return []
    kw = recipe.get("keywords")
    kws = kw if isinstance(kw, list) else [x.strip() for x in str(kw or "").split("،")]
    out = []
    for k in kws:
        k = k.strip()
        country = MARKER.get(k)
        if country and country != want and k not in (cuisine,):
            out.append(k)
    return out


def selftest():
    """صفحة سعودية فيها «مصري» لازم تفشل، وصفحة سعودية نضيفة لازم تعدّي."""
    bad = {"@type": "Recipe", "recipeCuisine": "سعودي",
           "keywords": "كبسة لحم ضاني، مصري، وصفات بيتي، مقادير، خطوات"}
    good = {"@type": "Recipe", "recipeCuisine": "سعودي",
            "keywords": "كبسة لحم ضاني، سعودي، السعودية، وصفات بيتي، مقادير، خطوات"}
    bad_hit = wrong_keywords(bad)
    good_hit = wrong_keywords(good)
    ok = bad_hit == ["مصري"] and not good_hit
    if not ok:
        print("FAIL selftest: the planted «مصري» on a Saudi page was not caught (caught %r), "
              "or the clean page tripped (%r)" % (bad_hit, good_hit))
    else:
        print("selftest: a Saudi page carrying «مصري» fails, a clean one passes")
    return ok


def main():
    ok = selftest()
    fails, n = [], 0
    for page in sorted(ROOT.glob("r/*/index.html")):
        txt = page.read_text(encoding="utf-8")
        recipe = None
        for block in LD.findall(txt):
            try:
                d = json.loads(block)
            except Exception:
                continue
            for node in d.get("@graph") or [d]:
                if isinstance(node, dict) and node.get("@type") == "Recipe":
                    recipe = node
        if not recipe:
            continue
        n += 1
        wrong = wrong_keywords(recipe)
        if wrong:
            fails.append("%s: keywords say %s but the page is %s"
                         % (page.parent.name, "، ".join(wrong),
                            CUISINE_COUNTRY.get((recipe.get("recipeCuisine") or "").strip(), "?")))
    print("keywords: %d page(s) checked, %d failure(s)" % (n, len(fails)))
    for f in fails:
        print("FAIL " + f)
    return 1 if (fails or not ok) else 0


if __name__ == "__main__":
    sys.exit(main())
