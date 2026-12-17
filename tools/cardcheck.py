#!/usr/bin/env python3
"""يفشل لو بطاقة «قبل ما تبدأي» أو «إزاي تحفظي الباقي» فيها بند مش مخصوص للطبق نفسه.

الشيك ده بيقفل الأخطاء اللي طلعت في مراجعة 15 ديسمبر 2025: بطاقة الحلو الناشف على كيك أو بسبوسة،
بطاقة السناك على ترمس، كلام فريزر لحمة على خضار مشوية، أداة مش مستخدمة في أي خطوة، وتنبيه تبريد
ناقص على أكل مطبوخ. أي فشل هنا يوقف النشر.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for i, a in enumerate(sys.argv):
    if a == "--root" and i + 1 < len(sys.argv):
        ROOT = pathlib.Path(sys.argv[i + 1]).resolve()
sys.path.insert(0, str(ROOT / "tools"))
import guide  # noqa: E402

PERISHABLE = {"stew", "soup", "rice", "pasta", "baked", "stuffed", "fish", "grill", "fried", "eggs",
              "pastry", "sweet_cream", "sweet_moist", "dairy", "salad", "dip", "other"}
DRY_ONLY = {"sweet_dry", "pantry", "snack", "jam", "pickle", "lupini", "sauce", "ice_cream",
            "drink_hot", "drink_cold", "bread"}
MEATWORDS = re.compile(r"لحمة|فراخ|اللحمة|الفراخ|لحم")
# صيغ الملاحظات الداخلية اللي اتسربت قبل كده لنص القارئ
NOTE_LEAK = re.compile(r"ملاحظات على المقادير|ملحوظة على المقادير|ملاحظة على المقادير|حسب المصدر|"
                       r"المصدر:\s|من كتاب|من الوصفة الأصلية")
# ألفاظ الأجهزة زي ما بتظهر في خطوات الصفحة نفسها (مش من نية المولّد)
DEVICE = {
    "فرن": r"فرن|اخبزي|اخبز|أخبز",
    "خلاط أو كبة": r"خلاط|محضر(?:ة)?\s*(?:ال)?طعام|مفرمة|فرامة|كبة كهربائية|"
                   r"(?:في|بال|ب|وعاء)\s*الكبة",
    "مضرب كهربائي أو عجانة": r"مضرب كهربائي|عجانة|عجّانة",
    "حلة ضغط": r"حلة ضغط",
    "ميكروويف": r"ميكروويف",
    "كيس حلواني": r"كيس حلواني|كيس الحلواني",
    "قلاية أو طاسة غويطة": r"زيت غزير|زيت غزي|قلاية|مقلاة عميقة|زيت يغطي",
    "طاجن فخار": r"طاجن فخار|طاجن الفخار|طاجن من الفخار",
    "قالب كيك": r"قالب كيك|قوالب كيك|قالب مدهون|قوالب كحك|قوالب معمول|قالب الإنجلش",
    "ترمومتر مطبخ": r"ترمومتر",
    "شواية": r"على الشواية|شواية فحم|شواية كهربا|شوّاية|على الفحم|على شواية",
}


def items(html, cls):
    m = re.search(r'<section class="rc-block %s"[^>]*>(.*?)</section>' % cls, html, re.S)
    if not m:
        return None
    return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip()
            for x in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S)]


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
        # ملاحظات داخلية (تبرير المقادير، كلام على المصدر) ممنوعة في أي نص القارئ بيشوفه
        vis = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ",
                      re.sub(r"<(script|style).*?</\1>", "", html, flags=re.S)))
        for note in NOTE_LEAK.findall(vis):
            fails.append((rid, "internal note leaked into reader text: " + note))
        b = guide.blocks(rec)
        cls, prot = b["cls"], guide._prot(rec, " ".join(str(x) for x in rec["ings"]))
        keep = items(html, "keep")
        prep = items(html, "prep") or []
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
                and not re.search(r"صلصة|بشاميل|مرقة|شوربة",
                             " ".join(" ".join(x) if isinstance(x, (list, tuple)) else str(x)
                                      for x in rec["ings"])):
            fails.append((rid, "sauce wording without a sauce"))
        # الأدوات: المقارنة بين اللي خطوات الصفحة نفسها بتقوله واللي مكتوب في بطاقتها المطبوعة
        msteps = re.search(r'<ol class="steps">(.*?)</ol>', html, re.S)
        page_steps = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
                      for x in re.findall(r"<li[^>]*>(.*?)</li>", msteps.group(1), re.S)] if msteps else []
        cook = " ".join(x for x in re.split(r"(?<=[.!؟])\s+", " ".join(page_steps))
                        if not guide.STORAGE_SENT.search(x))
        expected = {name for name, pat in DEVICE.items() if re.search(pat, cook)}
        said = set()
        for it in prep or []:
            m = re.search(r"هتحتاجي:\s*(.+?)\.?$", it)
            if m:
                said = {x.strip() for x in m.group(1).split("،") if x.strip()}
        for missing in sorted(expected - said):
            fails.append((rid, "the page's steps use %s but the tools card does not say it" % missing))
        for extra in sorted(said - expected):
            fails.append((rid, "the tools card says %s but the page's steps never use it" % extra))
        # بطاقة تخزين جاف على صفحة فيها بروتين حيواني: ده بالظبط غلط خبز العروك (لحمة مفرومة
        # في عجين وبطاقة "كيس مقفول في مكان جاف: يومين"). الفحص بيقرا المقادير والبطاقة،
        # مش قسم الصفحة، عشان ما يتكررش ولو حد رجّع القاعدة القديمة.
        ing_all = guide.STOCK_CUBE.sub(" ", " ".join(
            " ".join(x) if isinstance(x, (list, tuple)) else str(x) for x in rec["ings"]))
        if guide.ANIMAL_ING.search(ing_all) and re.search(r"كيس مقفول|علبة مقفولة في مكان جاف|مكان جاف: يومين", body):
            fails.append((rid, "dry-storage card on a page with meat, poultry, fish or cheese in its ingredients"))
        # «جهّزي بدري» ما تكررش خطوة موجودة، وما تناقضش الوصفة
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
        # البطاقة المطبوعة لازم تكون نفس اللي المولّد بيطلّعه دلوقتي: تعديل بالإيد في الصفحة
        # من غير ما يتكتب في tools/guide.py بيتمسح أول مرة حد يشغّل rx_recipe، فده بيتحول لفشل هنا.
        gen_keep = [re.sub(r"\s+", " ", x).strip() for x in b["keep"]]
        if keep != gen_keep:
            first = next((i for i, (a, e) in enumerate(zip(keep, gen_keep)) if a != e),
                         min(len(keep), len(gen_keep)))
            got = keep[first] if first < len(keep) else "(no line)"
            want = gen_keep[first] if first < len(gen_keep) else "(no line)"
            fails.append((rid, "keep card is not what the generator produces, line %d: page says \"%s\" and guide.py says \"%s\""
                          % (first + 1, got[:60], want[:60])))
        if cls == "lupini" and re.search(r"مقرمش|رخي|فرن 150", body):
            fails.append((rid, "snack wording on a lupini dish"))
        if cls == "pantry" and "مش محتاج" in body:
            fails.append((rid, "blanket 'no fridge needed' claim"))
        if "مش محتاج نقع" in pbody and re.search(r"نقع|منقوع", " ".join(page_steps)):
            fails.append((rid, "lentil note contradicts a soaking step"))
        if "يخمر" in pbody and re.search(r"تخمر|تختمر|يرتاح|ترتاح|مكان دافي", " ".join(page_steps)):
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
    # فحص الأمان: بيض نيء أو مكوّن حيواني نيء من غير طهي ولا بديل مبستر
    try:
        import donenesscheck as _dn
        _dnr = _dn.main()
    except SystemExit as e:
        _dnr = e.code
    except Exception as e:  # noqa: BLE001
        _dnr = None
        fails.append(("*", "donenesscheck could not run: %s" % e))
    if _dnr not in (0, None):
        fails.append(("*", "donenesscheck FAILED: a recipe has no doneness criterion"))
    try:
        import metacheck as _mc
        _mh, _mp, _mf = _mc.check(ROOT)
        fails.extend(_mf)
    except Exception as e:  # noqa: BLE001
        fails.append(("*", "metacheck could not run: %s" % e))
    try:
        import spellcheck as _sp
        _pn, _pf = _sp.check(ROOT)
        fails.extend(_pf)
    except Exception as e:  # noqa: BLE001
        fails.append(("*", "spellcheck could not run: %s" % e))
    try:
        import safetycheck as _sc
        _n, _sf = _sc.check(ROOT)
        fails.extend(_sf)
    except Exception as e:  # noqa: BLE001
        fails.append(("*", "safetycheck could not run: %s" % e))
    for rid, why in fails[:40]:
        print("FAIL %-34s %s" % (rid, why))
    print("cardcheck: %d page(s) checked, %d failure(s)" % (n, len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
