#!/usr/bin/env python3
"""فترة الانتظار بين أول الوصفة والأكل — الرقم من جملة الصفحة نفسها، مش تقدير.

كل قيمة هنا مأخوذة من خطوة مكتوبة في الصفحة، والحد الأدنى لو الخطوة بتقول مدى (4 لـ 6 ساعات = 4).
الصفحات اللي بتقول «ليلة كاملة» أو «طول الليل» بس مش موجودة هنا، لأن كده هيبقى تقدير.
"""
import json
import pathlib

# id: (دقائق، نوع الانتظار) — النوع بيحدد لفظ الشيب: تلاجة / تتبيلة / نقع / ثقل
# انتظار بيحصل جوّه خطوة تانية مش بعدها: مابيتزودش على الوقت الكلي ومابيتحطلوش شيب.
# الحالة: قرصان — نص ساعة راحة العجين بتحصل وانت مستنية المرق ساعة، فإضافتها = عدّ مزدوج.
REST_INSIDE = {
    "qursan": "المرق",
}

# الـspec هو مصدر الحقيقة لو حمل الحقول: دقايق الراحة ونوعها والخطوة اللي جواها.
# الخريطة فوق بتفضل للصفحات القديمة اللي ملهاش spec.
SPEC_DIR = pathlib.Path(__file__).resolve().parent.parent / "specs"


def spec_rest(rid):
    """(دقايق، نوع، جوّه خطوة إيه؟) من الـspec، أو None لو مش موجود."""
    f = SPEC_DIR / ("spec_%s.json" % rid)
    if not f.exists():
        return None
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None
    rec = d[0] if isinstance(d, list) and d else d
    if not isinstance(rec, dict) or not rec.get("rest"):
        return None
    return (int(rec["rest"]), rec.get("restKind") or "نقع", bool(rec.get("rest_inside")))


REST = {
    # تبريد وتتماسك بعد الشغل
    "eshta-baladi": (300, "تلاجة"),        # «حطيه في التلاجة 5 ساعات أو طول الليل»
    "tiramisu": (360, "تلاجة"),            # «سيبها 6 ساعات»
    "flan-caramel": (240, "تلاجة"),        # «4 ساعات قبل القلب»
    "basbousa-gawz-hind": (240, "تلاجة"),  # «سيبيه في التلاجة 4 ساعات على الأقل» (الخليط قبل الخبز)
    "layali-lubnan": (120, "تلاجة"),       # «ساعتين على الأقل، والأحسن 4 ساعات» — الحد الأدنى
    "esh-el-saraya": (180, "تلاجة"),       # «برّدي في التلاجة 3 ساعات»
    "creme-brulee": (120, "تلاجة"),        # «تلاجة ساعتين على الأقل»
    "saqdana-sago-milk-pudding": (60, "تلاجة"),  # «ننقلها إلى الثلاجة نحو ساعة» — الوقت الظاهر 10 دقايق طهي
    "saudi-pasta-yogurt-salad": (30, "تلاجة"),  # «نبرّدها نصف ساعة على الأقل» — الوقت الظاهر 30 دقيقة سلق وخلط
    "dijaj-mashwi-bil-forn": (1440, "تتبيلة"),  # «اتركها في الثلاجة لمدة يوم كامل»
    "mandi-dajaj-forn": (60, "تتبيلة"),  # «ليلة كاملة إن أمكن، أو ساعة على الأقل» — الحد الأدنى
    "custard": (120, "تلاجة"),             # «مدة مش أقل من ساعتين»
    "mahlabeya": (120, "تلاجة"),           # «ساعتين على الأقل»
    "subya-masrya": (120, "تلاجة"),        # «ساعتين على الأقل»
    # تتبيلة
    "siniya-samak-tahina": (60, "تتبيلة"),
    "mazbi-dajaj": (60, "تتبيلة"),   # «اتركيها في الثلاجة ساعة» قبل الطهي
    "harees-saudi": (720, "نقع"),
    "haneeth-lahm": (240, "تتبيلة"),
    "fasolia-bayda-lahm": (480, "نقع"),   # «انقعي من بالليل 8–12 ساعة» — الحد الأدنى 8 ساعات
    "mathloutha": (120, "نقع"),          # «انقعي الجريش ساعتين»
    "belila": (600, "نقع"),           # «انقعي ليلة كاملة 8–12 ساعة» — الحد الأدنى 10 ساعات   # «اتركيها في التلاجة 4 ساعات» قبل الطهي      # «قمح منقوع 12 ساعة على الأقل»  # «سيبيه على جنب ساعة» قبل الفرن — الوقت الظاهر 25 دقيقة فرن
    "bania-frakh": (120, "تتبيلة"),        # «ساعتين على الأقل في التلاجة»
    "biftik-masri": (120, "تتبيلة"),       # «حطي اللحم في التلاجة ساعتين»
    "dababis-broasted": (120, "تتبيلة"),   # «سيبيها في التلاجة ساعتين»
    "shawarma-firakh": (240, "تتبيلة"),    # «4 ساعات على الأقل أو طول الليل»
    "shish-tawook": (240, "تتبيلة"),       # «4 ساعات على الأقل (أو ليلة كاملة)»
    "shawarma-lahma-masry": (240, "تتبيلة"),  # «4 لـ 6 ساعات على الأقل» — الحد الأدنى
    "sodoor-tasa": (120, "تتبيلة"),        # «ساعتين في التلاجة»
    # نقع
    "balila-eg": (360, "نقع"),             # «انقعيه في التلاجة 6 ساعات»
    "asiir-kharroub": (480, "نقع"),        # «8 لـ 12 ساعة» — الحد الأدنى
    # كبس
    "gebna-turki-romy": (2880, "ثقل"),     # «48 لـ 72 ساعة» — الحد الأدنى
    # الدفعة السعودية (مش منشورة وقت الإضافة) — المصدر بيقول الأرقام دي بالحرف
    "zurbian": (240, "تتبيل"),    # «ضعه مغطى في الثلاجة أربع ساعات. والأربع هي الحد الأدنى»
    "murtabak": (60, "عجين"),     # راحة العجين «ساعة على الأقل»
}

# وصف إضافي بيتكتب في آخر الشيب زي ما المصدر بيقولها
QUALIFIER = {
    "zurbian": "(حد أدنى)",
}

AR = "٠١٢٣٤٥٦٧٨٩"


def num(n):
    """أرقام غربية زي باقي الصفحة (60 دقيقة)، مش هندية."""
    return str(n)


def hours_text(mins):
    """نص المدة بالعامية المصرية، من غير تحويل لأرقام مش موجودة."""
    h = mins / 60
    if mins == 30:
        return "نص ساعة"
    if mins < 60:
        # أقل من ساعة ومش نصها: بالدقايق زي باقي الموقع، لأن «0.4 ساعة» مش رقم بيقراه حد.
        # ٣-١٠ جمع («10 دقايق»)، و١١+ مفرد («25 دقيقة»)، والاتنين «دقيقتين».
        if mins == 2:
            return "دقيقتين"
        return "%s دقايق" % num(mins) if 3 <= mins <= 10 else "%s دقيقة" % num(mins)
    if mins == 90:
        return "ساعة ونص"
    if h == 2:
        return "ساعتين"
    if h == 1:
        return "ساعة"
    if h == int(h):
        hh = int(h)
        # 3-10 جمع، و11+ مفرد: «4 ساعات» و«48 ساعة»
        return "%s ساعات" % num(hh) if 3 <= hh <= 10 else "%s ساعة" % num(hh)
    return "%s ساعة" % num(round(h, 1))


def card_time_text(rid, active_min):
    """نص الوقت على الكارت: وقت المطبخ، ومكتوب جنبه هو بيمثل إيه.

    الكارت ممنوع يعرض رقم عريان يبان كأنه كل الوقت. الرقم = وقت الشغل اللي على
    الصفحة، وجنبه في كارت تاني سطر الانتظار. ولما يكون الشغل كله فرن بنسميه فرن.
    """
    if not isinstance(active_min, int):
        return None
    label = CARD_LABEL.get(rid)
    return ("%d دقيقة %s" % (active_min, label)) if label else ("%d دقيقة" % active_min)


def card_rest_text(rid):
    """سطر الانتظار على الكارت، أو None لو الصفحة مفيهاش سطر راحة."""
    return chip_text(rid)


# الصفحات اللي وقتها الظاهر كله فرن: الكارت بيقول «فرن» بدل ما يسيب الرقم عريان
CARD_LABEL = {
    "siniya-samak-tahina": "فرن",
}

# الصفحات اللي خطوتها بتقول مدى: القيمة المحسوبة هي الحد الأدنى، والنص بيحكي المدى زي ما الخطوة قالته
RANGE_TEXT = {
    "shawarma-lahma-masry": "4 لـ 6 ساعات",
    "asiir-kharroub": "8 لـ 12 ساعة",
    "gebna-turki-romy": "48 لـ 72 ساعة",
}


def rest_inside(rid):
    """الراحة بتحصل جوّه خطوة متوقّتة بالفعل؟ الـspec بيقول اسم الخطوة، والخريطة القديمة بتقول آه."""
    sr = spec_rest(rid)
    if sr is not None:
        return sr[2]
    return rid in REST_INSIDE


def rest_minutes(rid):
    """(دقايق، نوع) من الـspec لو موجود، وإلا من الخريطة."""
    sr = spec_rest(rid)
    if sr is not None:
        return sr[0], sr[1]
    v = REST.get(rid)
    return (v[0], v[1]) if v else (None, None)


def total_minutes(rid, active_min):
    """الوقت الكلي المسنود: زمن الشغل الظاهر على الصفحة + فترة الانتظار (الحد الأدنى لو مدى).

    ده أقل وقت ممكن تعدي من أول الوصفة لحد الأكل، مش تقدير: الاتنين مكتوبين في الصفحة.
    والراحة اللي جوّه خطوة متوقّتة مش بتتضاف تاني.
    """
    if not isinstance(active_min, int):
        return active_min
    if rest_inside(rid):
        return active_min
    mins, _ = rest_minutes(rid)
    if mins is None:
        return active_min
    return active_min + mins


def chip_text(rid):
    """نص الشيب الزيادة، أو None لو مفيش قيمة مسنودة."""
    mins, kind = rest_minutes(rid)
    if mins is None:
        return None
    span = RANGE_TEXT.get(rid) or hours_text(mins)
    word = {
        "تلاجة": "في التلاجة",
        "تتبيلة": "في التتبيلة",
        "تتبيل": "تتبيل",
        "نقع": "نقع",
        "ثقل": "تحت الثقل",
        "عجين": "راحة عجين",
    }.get(kind)
    if not word:
        return None
    # الراحة اللي بتحصل جوّه خطوة متوقّتة أصلًا مش وقت زيادة: «منها»، مش «+»
    out = ("منها %s %s" if rest_inside(rid) else "+ %s %s") % (span, word)
    q = QUALIFIER.get(rid)
    if q:
        out = "%s %s" % (out, q)
    return out


def pages_with_rest():
    """كل الصفحات اللي ليها انتظار: من الخريطة، أو من الخريطة المتداخلة، أو من الـspec."""
    ids = set(REST) | set(REST_INSIDE)
    if SPEC_DIR.exists():
        for f in SPEC_DIR.glob("spec_*.json"):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            rec = d[0] if isinstance(d, list) and d else d
            if isinstance(rec, dict) and rec.get("rest"):
                ids.add(rec.get("id") or f.stem.replace("spec_", ""))
    return sorted(ids)
