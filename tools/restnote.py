#!/usr/bin/env python3
"""شيب فترة الانتظار في صفحة الوصفة + شيل totalTime من الـJSON-LD + حقول data.js.

    python3 tools/restnote.py            # يعرض اللي هيتغير
    python3 tools/restnote.py --write    # يكتب
"""
import io, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
LINE = '<p class="rest-line">+ %s %s</p>'


def chip_parts(rid):
    v = rest.REST.get(rid)
    if not v:
        return None
    mins, kind = v
    word = {"تلاجة": "في التلاجة", "تتبيلة": "في التتبيلة", "نقع": "نقع", "ثقل": "تحت الثقل"}[kind]
    span = rest.RANGE_TEXT.get(rid) or rest.hours_text(mins)
    return span, word


def apply_page(rid):
    p = ROOT / "r" / rid / "index.html"
    if not p.exists():
        # صفحات لسه ما اتبنتش (الدفعة السعودية): القيمة محفوظة في الخريطة، والشيب بيتحط لما الصفحة تيجي
        return "no-page"
    s = p.read_text(encoding="utf-8")
    parts = chip_parts(rid)
    if not parts:
        return "no-value"
    h, word = parts
    line = LINE % (h, word)
    found = re.findall(r'<p class="rest-line">.*?</p>', s, re.S)
    if len(found) > 1:
        # سطرين = خطأ. بنرفض نكتب بدل ما نصلّحه بصمت أو نضيف تالت.
        return "duplicate"
    if len(found) == 1 and found[0] == line:
        # السطر موجود صح: بس لو totalTime رجع تاني بيتشال، وده التغيير الوحيد المسموح
        if '"totalTime"' in s:
            s2 = re.sub(r',"totalTime":"PT[0-9]+M"', "", s)
            if s2 != s:
                if WRITE:
                    p.write_text(s2, encoding="utf-8")
                return "changed"
        return "ok"
    if len(found) == 1:
        # السطر موجود بنص مختلف: بنستبدله في مكانه
        s = s[:s.index(found[0])] + line + s[s.index(found[0]) + len(found[0]):]
    else:
        m = re.search(r'<ul class="facts">.*?</ul>', s, re.S)
        if not m:
            return "no-facts"
        s = s[:m.end()] + "\n  " + line + s[m.end():]
    # totalTime بيتشال لما فيه فترة انتظار
    s2 = re.sub(r',"totalTime":"PT[0-9]+M"', "", s)
    if s2 != s:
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
