#!/usr/bin/env python3
"""يفشل لو بطاقة «قبل ما تبدأي» أو «إزاي تحفظي الباقي» فيها بند مش مخصوص للطبق نفسه.

الشيك ده بيقفل الأخطاء اللي طلعت في مراجعة 15 ديسمبر 2025: بطاقة الحلو الناشف على كيك أو بسبوسة،
بطاقة السناك على ترمس، كلام فريزر لحمة على خضار مشوية، أداة مش مستخدمة في أي خطوة، وتنبيه تبريد
ناقص على أكل مطبوخ. أي فشل هنا يوقف النشر.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import guide  # noqa: E402

PERISHABLE = {"stew", "soup", "rice", "pasta", "baked", "stuffed", "fish", "grill", "fried", "eggs",
              "pastry", "sweet_cream", "sweet_moist", "dairy", "salad", "dip", "other"}
DRY_ONLY = {"sweet_dry", "pantry", "snack", "jam", "pickle", "lupini", "sauce", "ice_cream",
            "drink_hot", "drink_cold", "bread"}
MEATWORDS = re.compile(r"لحمة|فراخ|اللحمة|الفراخ|لحم")


def items(html, cls):
    m = re.search(r'<section class="rc-block %s"[^>]*>(.*?)</section>' % cls, html, re.S)
    if not m:
        return None
    return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip()
            for x in re.findall(r"<li>(.*?)</li>", m.group(1), re.S)]


def main():
    recs = {r["id"]: r for r in guide.recipes()}
    fails = []
    n = 0
    for page in sorted((ROOT / "r").glob("*/index.html")):
        rid = page.parent.name
        rec = recs.get(rid)
        if not rec:
            continue
        n += 1
        html = page.read_text(encoding="utf-8")
        b = guide.blocks(rec)
        cls, prot = b["cls"], guide._prot(rec, " ".join(str(x) for x in rec["ings"]))
        keep = items(html, "keep")
        if not keep:
            fails.append((rid, "no keep card"))
            continue
        if len(set(keep)) != len(keep):
            fails.append((rid, "duplicate bullet"))
        for x in keep:
            if not re.search(r"[.؟]$", x):
                fails.append((rid, "unfinished: " + x[:40]))
        body = " ".join(keep)
        # قاعدة الساعتين لازم تكون على أي أكل مطبوخ أو فيه لبن
        if cls in PERISHABLE and "ساعتين" not in body:
            fails.append((rid, "missing two-hour rule (%s)" % cls))
        # الحلو الناشف مش بيتحفظ في التلاجة كأول حل، والحلو الرطب مش في علبة أسبوع
        if cls == "sweet_dry" and "لحد أسبوع" not in body:
            fails.append((rid, "dry sweet without tin rule"))
        if cls in ("sweet_moist", "sweet_cream") and "لحد أسبوع" in body:
            fails.append((rid, "moist sweet kept a week at room temperature"))
        # كلام لحمة في طبق مش لحمة
        if cls in ("grill", "stew", "baked", "fried", "rice", "pasta") and prot == "veg" \
                and MEATWORDS.search(body):
            fails.append((rid, "meat wording on a veg dish"))
        # صوص في طبق مفيهوش صوص
        if cls == "stew" and "الصلصة نشفت" in body \
                and not re.search(r"صلصة|بشاميل|مرقة|شوربة", " ".join(rec["ings"])):
            fails.append((rid, "sauce wording without a sauce"))
        # الأداة لازم تكون مستخدمة في خطوة
        steps = " ".join(rec["steps"])
        for tool in b["tools"]:
            pat = {"خلاط أو كبة": r"خلاط|محضر(?:ة)?\s*(?:ال)?طعام|مفرمة|فرامة|كبة كهربائية|"
                                  r"(?:في|بال|ب|وعاء)\s*الكبة",
                   "شواية": guide.SHAWAYA.pattern,
                   "طاجن فخار": r"طاجن فخار|طاجن الفخار|طاجن من الفخار",
                   "ترمومتر مطبخ": r"ترمومتر",
                   "كيس حلواني": r"كيس حلواني|كيس الحلواني",
                   "مضرب كهربائي أو عجانة": r"مضرب كهربائي|عجانة|عجّانة",
                   "حلة ضغط": r"حلة ضغط", "ميكروويف": r"ميكروويف",
                   "قالب كيك": r"قالب|قوالب",
                   "قلاية أو طاسة غويطة": r"زيت غزير|زيت غزي|قلاية|مقلاة عميقة|زيت يغطي"}.get(tool, r"فرن|اخبزي|اخبز|أخبز")
            if not re.search(pat, steps):
                fails.append((rid, "tool not in the steps: " + tool))
        # «جهّزي بدري» ما تكررش خطوة موجودة، وما تناقضش الوصفة
        prep = items(html, "prep") or []
        pbody = " ".join(prep)
        if "جهّزي بدري" in pbody and re.search(r"مش محتاج", pbody):
            fails.append((rid, "negation under prep-ahead"))
        # بطاقة الحفظ ما تناقضش جملة تخزين في الوصفة نفسها
        for sent in re.split(r"(?<=[.!؟])\s+", " ".join(rec["steps"])):
            if not guide.STORAGE_STEP.search(sent) or not guide.STORAGE_CUE.search(sent):
                continue
            if guide.INGREDIENT_ONLY.search(sent) and not re.search(r"بعدها|بعد ما", sent):
                continue
            if "التلاجة" not in body:
                fails.append((rid, "card has no fridge line but the recipe stores it in the fridge"))
                break
        if cls == "lupini" and re.search(r"مقرمش|رخي|فرن 150", body):
            fails.append((rid, "snack wording on a lupini dish"))
        if cls == "pantry" and "مش محتاج" in body:
            fails.append((rid, "blanket 'no fridge needed' claim"))
        if "مش محتاج نقع" in pbody and re.search(r"نقع|منقوع", steps):
            fails.append((rid, "lentil note contradicts a soaking step"))
        if "يخمر" in pbody and re.search(r"تخمر|تختمر|يرتاح|ترتاح|مكان دافي", steps):
            fails.append((rid, "proofing advice repeats the recipe's own rest step"))
    # انحدار: بطاقة الفشار (سناك) ممنوعة ترجع على الترمس، والحلو المطهو بالشربات مش ناشف
    for rid, want in (("terms-beldi", "lupini"), ("tirmis-mmallah", "lupini"),
                      ("atayef-mokassarat", "sweet_moist"), ("konafa-mabrouma-fostok", "sweet_moist")):
        rec = recs.get(rid)
        if rec and guide.blocks(rec)["cls"] != want:
            fails.append((rid, "regression: expected class %s" % want))
    for rid in ("foul-medammes", "kofta-daoud", "korat-shokolata", "masoub", "pesto-pasta",
                "shatta-masry", "thoumia", "zebdet-folsodani"):
        rec = recs.get(rid)
        if rec and "خلاط أو كبة" not in guide.blocks(rec)["tools"]:
            fails.append((rid, "regression: food processor missing from the card"))
    for rid, why in fails[:40]:
        print("FAIL %-34s %s" % (rid, why))
    print("cardcheck: %d page(s) checked, %d failure(s)" % (n, len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
