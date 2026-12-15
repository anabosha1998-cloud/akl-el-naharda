#!/usr/bin/env python3
"""The two guidance blocks a recipe page carries: what to get ready before you start, and how to
keep what is left over.

Everything here is read off the recipe itself - its own ingredient rows, its own steps, its own
tags - so the page never tells the cook something the recipe does not already do. The maps below
are the whole vocabulary; there is no per-dish prose to drift out of date.

    python3 tools/guide.py --sample 6      # print the blocks for a few recipes
    python3 tools/guide.py --coverage      # how many recipes get each line
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# أدوات مش كل بيت عنده. اللي في كل مطبخ (حلة، طاسة، مصفاة) مش مكتوب عشان ما يبقاش حشو
EQUIP = [
    ("فرن", r"فرن|صينية|صواني|بايركس|طاجن|قوالب|قالب"),
    ("خلاط أو كبة", r"خلاط|كبة|محضر طعام"),
    ("مضرب كهربائي أو عجانة", r"مضرب كهربائي|عجانة"),
    ("حلة ضغط", r"حلة ضغط"),
    ("شواية", r"شواية|شوّاية|شوّي|على الشواية"),
    ("ميكروويف", r"ميكروويف"),
    ("كيس حلواني", r"كيس حلواني|الحلواني"),
    ("قلاية أو طاسة غويطة", r"زيت غزير|غزير|اقلي في زيت كثير|قلاية"),
    ("قوالب كيك", r"قوالب كيك|قالب كيك|قالب مدهون"),
]

# الحاجات اللي محتاجة وقت قبل الطبخ. القاعدة: لو خطوة من خطوات الوصفة بتقولها، مش بنكرّرها
PREP = [
    ("الحمص", r"حمص",
     r"نقع|انقع|ينقع|اسلقي الحمص|سلق الحمص",
     "الحمص محتاج نقع 8 ساعات (أو من بالليل) وسلق قبل ما تبدأي، أو هاتي حمص مسلوق جاهز."),
    ("الفول", r"فول",
     r"نقع|انقع|ينقع",
     "الفول الناشف محتاج نقع من بالليل وسلق طويل، أو استعملي فول مدمس معلب على طول."),
    ("الخميرة", r"خميرة",
     r"تخمر|يخمر|خمّر|يستريح|تخمير",
     "العجين محتاج يخمر من ساعة لساعتين، فاحسبي الوقت ده بره وقت الطبخ."),
    ("الرقائق", r"جلاش|رقائق|فيلو",
     r"طلّعيها|طلعيها|تفك|تسيح",
     "الرقائق لو مجمدة، طلّعيها من الفريزر قبلها بساعة وخليها مغطية بفوطة."),
    ("ورق العنب", r"ورق عنب",
     r"اسلقي الورق|سلق الورق|يستوي الورق",
     "ورق العنب محتاج سلق سريع في مية مغلية قبل الحشي لو مش مسلوق جاهز."),
    ("العدس", r"عدس",
     r"نقع|انقع|ينقع",
     "العدس مش محتاج نقع، اغسليه وانقّيه من الحصى وخلاص."),
]

# بنود بتقول «مش محتاج» مش مكانها تحت «جهّزي بدري»: دي ملاحظة، وليها سطرها لوحدها
NOTES = {"العدس"}

# تصنيف الطبخة بيحدد كلام الحفظ. الترتيب هو الأولوية: أول قسم يطابق هو اللي بيتكتب
SWEET_TAGS = {"حلو", "حلويات", "كيك", "بسكويت"}
STEW_TAGS = {"لحوم", "لحمة", "فراخ", "غدا", "خضار", "طاجن", "شتوي", "صعيدي", "تراثي", "عزومة", "كسكسي", "فتة"}
DRINK_START = re.compile(r"^(عصير|سحلب|شاي|تمر هندي|خشاف|عرقسوس|كركديه|عيران|قهوة|مشروب|سموذي|لبن بالشوكولاتة)")

# تصنيف الطبخة بيحدد كلام الحفظ. الترتيب هو الأولوية: أول قسم يطابق هو اللي بيتكتب
CLASSES = [
    ("preserve", lambda r, t, i: bool({"مونة", "تخليل", "تجفيف"} & set(r["tags"]))
     or re.search(r"مخلل|طرشي|طرشى|مونة|مربى|زيتون|بسطرمة|فسيخ", t)),
    ("drink", lambda r, t, i: "مشروب" in r["tags"] or DRINK_START.search(t)),
    ("sweet_cream", lambda r, t, i: (r["c"] in ("helw", "saudi-helw") or SWEET_TAGS & set(r["tags"]))
     and re.search(r"كريمة|قشطة|زبادي|لبن|جبنة|موس|مهلبية", i)),
    ("sweet_dry", lambda r, t, i: r["c"] in ("helw", "saudi-helw") or SWEET_TAGS & set(r["tags"])),
    ("soup", lambda r, t, i: "شوربة" in r["tags"] or "شوربة" in t),
    ("fish", lambda r, t, i: {"سمك", "بحري"} & set(r["tags"])),
    ("stuffed", lambda r, t, i: re.search(r"محشي|ورق عنب|كرنب محشي|فلفل محشي|كوسة محشي", t)),
    ("fried", lambda r, t, i: "مقلي" in r["tags"] or re.search(r"سمبوسك|طعمية|بطاطس محمرة|كفتة مقلية|دجاج مقلي|باذنجان مقلي", t)),
    ("bread", lambda r, t, i: {"عيش", "مخبوزات"} & set(r["tags"]) or re.search(r"فطير|بتاو|شمسي|عجينة|مخبوز|بريوش|باجيت|عيش بلدي", t)),
    ("rice", lambda r, t, i: "أرز" in r["tags"] or re.search(r"كشري|فتة|رز|أرز", t)),
    ("salad", lambda r, t, i: {"مقبلات", "سلطة"} & set(r["tags"]) or re.search(r"سلطة|طحينة|بابا غنوج|طرشي|مخلل|غموس", t)),
    ("baked", lambda r, t, i: bool({"في الفرن", "فرن", "طواجن", "معجنات"} & set(r["tags"]))),
    ("stew", lambda r, t, i: bool(STEW_TAGS & set(r["tags"]))),
]

KEEP = {
    "stew": [
        "في التلاجة: يومين في علبة مقفولة.",
        "في الفريزر: ينفع، لحد شهرين، وسيبيه يبرد خالص قبل ما تجمّديه.",
        "التسخين: على نار هادية مع شوية مية، وقلّبي لحد ما يسخن لآخره.",
    ],
    "soup": [
        "في التلاجة: يومين في برطمان مقفول.",
        "في الفريزر: ينفع لحد شهرين في علبة محكمة، وسيبيه يبرد خالص الأول.",
        "التسخين: على النار لحد ما تغلي غلوة واحدة، وبعدها ظبّطي الملح.",
    ],
    "rice": [
        "في التلاجة: يوم واحد، وبحد أقصى يومين.",
        "الرز المطبوخ برّديه بسرعة في صينية مفرودة بدل ما تسيبيه في الحلة.",
        "التسخين: على البخار أو في الميكروويف مع شوية مية، ولازم يسخن لآخره.",
    ],
    "fried": [
        "في التلاجة: يوم واحد، والأحسن تاكليها طازة.",
        "في الفريزر: مش هترجع مقرمشة زي الأول، فالأفضل ما تجمّدهاش.",
        "التسخين: في الفرن أو طاسة على نار عالية، مش ميكروويف، عشان ما تطراش.",
    ],
    "stuffed": [
        "في التلاجة: يومين في علبة مقفولة.",
        "في الفريزر: ينفع لحد شهرين، والأحسن تجمّديه قبل ما يتسلق.",
        "التسخين: في الفرن مغطي بورق فويل شوية، أو على البخار.",
    ],
    "bread": [
        "في التلاجة: يومين في كيس مقفول، والفطير البلدي بيفضل طري أكتر في الفوطة.",
        "في الفريزر: أحسن حاجة ليه، لحد 3 شهور، وطلّعيه على طول وقت الأكل.",
        "التسخين: دقيقتين في فرن سخن أو توستر، وبيرجع طري.",
    ],
    "sweet_cream": [
        "في التلاجة: يومين أو 3، وغطيه عشان ما ينشفش.",
        "في الفريزر: مش مناسب للحلويات اللي فيها كريمة أو قشطة.",
        "قبل التقديم: طلّعيه من التلاجة بربع ساعة، وبيكون أطعم ساقع شوية مش متلج.",
    ],
    "sweet_dry": [
        "في علبة مقفولة: لحد أسبوع، وبعيد عن الشمس.",
        "في الفريزر: ينفع شهرين، وسيبيه يفك في العلبة المقفولة.",
        "قبل التقديم: لو نشف، دقيقة في فرن دافي بترجّعه طري.",
    ],
    "fish": [
        "في التلاجة: يوم واحد، ومتعيدي تسخينه أكتر من مرة.",
        "في الفريزر: السمك النيء ينفع شهر، والمطبوخ الأفضل تاكليه قبل كده.",
        "التسخين: في الفرن أو طاسة على نار متوسطة، وسخّنيه لآخره.",
    ],
    "salad": [
        "في التلاجة: يومين في علبة مقفولة.",
        "في الفريزر: مش مناسب.",
        "قبل التقديم: قدّميه ساقع، ولو فيه طحينة قلّبيها كويس.",
    ],
    "preserve": [
        "ده صنف مونة: مكانه التلاجة بعد ما يخلص، وبشرط إنه متغطي ومحلول الملح فوقه.",
        "استعملي معلقة ناشفة ونضيفة كل مرة، وما تسيبيهوش بره التلاجة.",
        "لو طلع عليه عفن أو ريحة وحشة، ارميه كله وما تدوقيهوش.",
    ],
    "baked": [
        "في التلاجة: يومين في علبة مقفولة.",
        "في الفريزر: ينفع لحد شهرين، وسيبيه يبرد خالص الأول.",
        "التسخين: في فرن دافي 10 دقايق مغطي بورق فويل، أو ميكروويف لو مستعجلة.",
    ],
    "other": [
        "في التلاجة: يومين في علبة مقفولة.",
        "في الفريزر: حسب الطبخة، ولو فيها لبن أو بيض مش بننصح بتجميدها.",
        "التسخين: لازم تتسخن لآخرها قبل الأكل، ومتعيدي تسخينها أكتر من مرة.",
    ],
    "drink": [
        "في التلاجة: يوم واحد، والأحسن تشربيه في نفس اليوم.",
        "في الفريزر: مش مناسب.",
        "قبل التقديم: قدّميه ساقع، وقلّبيه لو كان فيه لبن أو زبادي.",
    ],
}

COOL = "متسيبيهاش برّه التلاجة أكتر من ساعتين بعد ما تجهز، وسيبيها تبرد قبل ما تدخليها."
# الأصناف اللي قاعدة الساعتين بتخصها. الفطير والحلو الناشف والمشروبات والمونة ليهم كلامهم
COOL_CLASSES = {"stew", "soup", "rice", "fish", "salad", "baked", "stuffed", "sweet_cream", "other", "fried"}


AR = r"[\u0621-\u064A]"


def _word(pat):
    """Match a word, not a piece of a longer one: «عيش محمص» must not read as chickpeas."""
    return r"(?<!%s)(?:ال)?(?:%s)(?!%s)" % (AR, pat, AR)


def _class(rec, title_text, ings_text):
    for name, test in CLASSES:
        if test(rec, title_text, ings_text):
            return name
    return "other"


def blocks(rec, ing_texts=None, step_texts=None):
    """The two blocks for one recipe: («قبل ما تبدأي», «إزاي تحفظي الباقي»)."""
    ings = ing_texts if ing_texts is not None else list(rec.get("ings") or [])
    ings = [" ".join(x) if isinstance(x, (list, tuple)) else str(x) for x in ings]
    steps = step_texts if step_texts is not None else list(rec.get("steps") or [])
    ings_s = " ".join(ings)
    steps_s = " ".join(steps)
    whole = ings_s + " " + steps_s

    # الأدوات بتتقرا من خطوات الوصفة بس: اسم الطبق أو اسم مكوّن (طاجن، صينية) مش دليل إن فيه فرن
    tools = [name for name, pat in EQUIP if re.search(pat, steps_s)]

    prep, notes = [], []
    for name, ing_pat, step_pat, line in PREP:
        if not re.search(_word(ing_pat), ings_s):
            continue
        if name == "الحمص" and not re.search(_word(r"حمص (ناشف|جاف)"), ings_s):
            continue
        if re.search(step_pat, steps_s):
            continue
        (notes if name in NOTES else prep).append(line)

    cls = _class(rec, rec.get("t", "") + " " + rec.get("id", ""), ings_s)
    keep = ([COOL] if cls in COOL_CLASSES else []) + KEEP[cls]
    return {"tools": tools, "prep": prep, "notes": notes, "keep": keep, "cls": cls}


def recipes():
    s = (ROOT / "assets/data.js").read_text(encoding="utf-8")
    a = s.index("[", s.index("window.RECIPES"))
    recs, _ = json.JSONDecoder().raw_decode(s[a:])
    return recs


def main():
    R = recipes()
    if "--coverage" in sys.argv:
        import collections
        cls = collections.Counter()
        ntools = nprep = 0
        for r in R:
            b = blocks(r)
            cls[b["cls"]] += 1
            ntools += 1 if b["tools"] else 0
            nprep += 1 if b["prep"] else 0
        print("recipes", len(R))
        print("classes", cls.most_common())
        print("with tools", ntools, "with prep", nprep)
        return 0
    n = 6
    if "--sample" in sys.argv:
        n = int(sys.argv[sys.argv.index("--sample") + 1])
    for r in R[:n] if "--sample" in sys.argv else []:
        b = blocks(r)
        print("##", r["id"], r["t"], "|", b["cls"])
        print("   tools:", b["tools"])
        for p in b["prep"]:
            print("   prep:", p)
        for k in b["keep"]:
            print("   keep:", k)
    return 0


if __name__ == "__main__":
    sys.exit(main())
