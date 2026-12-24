#!/usr/bin/env python3
"""سطر الراحة في صفحة الوصفة + الوقت الكلي المسنود في الـJSON-LD + حقول data.js.

الوقت الكلي = الوقت الظاهر على الصفحة (وقت الشغل) + فترة الانتظار، والحد الأدنى لو الخطوة
بتقول مدى. الرقمين الاتنين مكتوبين في الصفحة، فالناتج أقل وقت ممكن تعدي من أول الوصفة
لحد الأكل — مش تقدير. قبل كده كان totalTime بيتشال لما يتضاف سطر راحة، فالصفحة كانت
بتقول وقت في الشيب ووقت في الوصف من غير وقت كلي في البيانات المهيكلة.

    python3 tools/restnote.py            # يعرض اللي هيتغير
    python3 tools/restnote.py --write    # يكتب
"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
LINE = '<p class="rest-line">%s</p>'
FACTS_MIN = re.compile(r'<ul class="facts">\s*<li><b><bdi>(\d+)</bdi></b><span>(?:دقيقة|دقائق)</span>')


def visible_minutes(s):
    """الوقت الظاهر في أول شيب في صفحة الوصفة (وقت الشغل، من غير الراحة)."""
    m = FACTS_MIN.search(s)
    return int(m.group(1)) if m else None


def set_total_time(s, rid):
    """يحط totalTime = وقت الشغل + الراحة. بيرجع النص الجديد (أو نفسه لو مفيش تغيير)."""
    active = visible_minutes(s)
    if active is None:
        return s
    total = rest.total_minutes(rid, active)
    if total is None:
        return s
    want = '"totalTime":"PT%dM"' % total
    cur = re.search(r'"totalTime":"PT\d+M"', s)
    if cur:
        if cur.group(0) == want:
            return s
        return s[:cur.start()] + want + s[cur.end():]
    # مفيش totalTime: بيتحط بعد مصفوفة الخطوات جوه كائن الوصفة، فيبقى ترتيب المفاتيح زي المولّد
    key = '"recipeInstructions":'
    i = s.find(key)
    if i < 0:
        return s
    k = i + len(key)
    while k < len(s) and s[k] not in "[{":
        k += 1
    if k >= len(s) or s[k] != "[":
        return s
    depth = 0
    while k < len(s):
        c = s[k]
        if c == '"':
            k += 1
            while k < len(s) and s[k] != '"':
                k += 2 if s[k] == "\\" else 1
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                break
        k += 1
    return s[:k + 1] + "," + want + s[k + 1:]


def apply_page(rid):
    p = ROOT / "r" / rid / "index.html"
    if not p.exists():
        # صفحات لسه ما اتبنتش: القيمة محفوظة في الخريطة، والشيب بيتحط لما الصفحة تيجي
        return "no-page"
    s = p.read_text(encoding="utf-8")
    text = rest.chip_text(rid)
    if not text:
        return "no-value"
    inside = rid in getattr(rest, "REST_INSIDE", {})
    line = LINE % text
    found = re.findall(r'<p class="rest-line">.*?</p>', s, re.S)
    if len(found) > 1:
        # سطرين = خطأ. بنرفض نكتب بدل ما نصلّحه بصمت أو نضيف تالت.
        return "duplicate"
    # لازم نتتبّع تغيير السطر نفسه، مش نقارن s2 بـ s بعد ما السطر دخل في s:
    # لو totalTime مضبوط أصلًا، set_total_time بترجّع النص زي ما هو، والمقارنة
    # القديمة كانت بتقول «ok» وتسيب السطر مش مكتوب في الملف.
    changed = False
    if inside:
        # الانتظار جوّه خطوة موجودة: الشيب بيوصفه، ومفيش سطر راحة تاني على الصفحة
        if found:
            s = s[:s.index(found[0])] + s[s.index(found[0]) + len(found[0]):]
            changed = True
        s2 = set_total_time(s, rid)
        if s2 != s:
            changed = True
        if changed:
            if WRITE:
                p.write_text(s2, encoding="utf-8")
            return "changed"
        return "ok"
    if len(found) == 1:
        # السطر موجود بنص مختلف: بنستبدله في مكانه
        if found[0] != line:
            s = s[:s.index(found[0])] + line + s[s.index(found[0]) + len(found[0]):]
            changed = True
    else:
        m = re.search(r'<ul class="facts">.*?</ul>', s, re.S)
        if not m:
            return "no-facts"
        s = s[:m.end()] + "\n  " + line + s[m.end():]
        changed = True
    s2 = set_total_time(s, rid)
    if s2 != s:
        changed = True
    if changed:
        if WRITE:
            p.write_text(s2, encoding="utf-8")
        return "changed"
    return "ok"


def apply_data():
    changed = 0
    for f in (ROOT / "assets" / "data.js", ROOT / "docs" / "assets" / "data.js"):
        txt = f.read_text(encoding="utf-8")
        start = txt.index("[", txt.index("window.RECIPES"))
        arr, end = json.JSONDecoder().raw_decode(txt[start:])
        for rec in arr:
            v = rest.REST.get(rec.get("id"))
            if v:
                if rec.get("rest") != v[0] or rec.get("restKind") != v[1]:
                    rec["rest"] = v[0]
                    rec["restKind"] = v[1]
                    changed += 1
                chip = rest.chip_text(rec.get("id"))
                if chip and rec.get("crest") != chip:
                    rec["crest"] = chip
                    changed += 1
        body = json.dumps(arr, ensure_ascii=False, separators=(",", ":"))
        out = txt[:start] + body + txt[start + end:]
        if WRITE and out != txt:
            f.write_text(out, encoding="utf-8")
    return changed


if __name__ == "__main__":
    from collections import Counter
    c = Counter()
    # فحص أول: لو أي صفحة فيها سطرين، بنقف قبل أي كتابة
    pre = []
    for rid in rest.REST:
        fp = ROOT / "r" / rid / "index.html"
        if not fp.exists():
            continue
        txt = fp.read_text(encoding="utf-8")
        if len(re.findall(r'<p class="rest-line">.*?</p>', txt, re.S)) > 1:
            pre.append(rid)
    if pre:
        print("REFUSED: %d page(s) carry two rest lines: %s" % (len(pre), ", ".join(pre)))
        print("nothing written.")
        sys.exit(1)
    dup = []
    for rid in rest.REST:
        r = apply_page(rid)
        c[r] += 1
        if r == "duplicate":
            dup.append(rid)
        elif r not in ("ok", "changed", "no-page"):
            print("!!", rid, r)
    print("pages:", dict(c))
    if dup:
        print("REFUSED: %d page(s) carry two rest lines: %s" % (len(dup), ", ".join(dup)))
        sys.exit(1)
    print("data.js records touched:", apply_data())
