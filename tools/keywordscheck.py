#!/usr/bin/env python3
"""كلمات الوصفة في البيانات المهيكلة لازم تطابق قسم الصفحة، مش قسم تاني.

الصفحة السعودية اللي كلماتها فيها «مصري» بتقول لمحرّك البحث حاجة والسطر المرئي بيقول حاجة تانية.
الفحص بيقارن كلمة البلد في keywords مع recipeCuisine، وبيفشل لو فيه بلد تاني.

    python3 tools/keywordscheck.py
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
COUNTRY = {"مصري": "مصر", "حلو مصري": "مصر", "لبناني": "لبنان", "فرنسي": "فرنسا",
           "إيطالي": "إيطاليا", "عراقي": "العراق", "سعودي": "السعودية", "حلو سعودي": "السعودية"}
COUNTRIES = set(COUNTRY.values()) | {"خليجي", "مغربي", "تركي", "سوري", "مصر", "لبنان", "فرنسا",
                                     "إيطاليا", "العراق", "السعودية"}


def main():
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
        cuisine = (recipe.get("recipeCuisine") or "").strip()
        want = COUNTRY.get(cuisine)
        if not want:
            continue
        kw = recipe.get("keywords")
        kws = kw if isinstance(kw, list) else [x.strip() for x in str(kw or "").split("،")]
        wrong = [k for k in kws if k in COUNTRIES and k != want and k not in (cuisine,)]
        if wrong:
            fails.append("%s: keywords say %s but the page is %s" % (page.parent.name, "، ".join(wrong), want))
    print("keywords: %d page(s) checked, %d failure(s)" % (n, len(fails)))
    for f in fails:
        print("FAIL " + f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
