#!/usr/bin/env python3
"""أي صفحة عليها سطر راحة لازم يكون في بياناتها المهيكلة totalTime مسنود.

الصفحة اللي بتقول «45 دقيقة» وتحتها «+ 4 ساعات في التتبيلة» لازم يكون وقتها الكلي في
الـJSON-LD = 45 + 240 = 285 دقيقة. الفحص بيمسك الحالتين: totalTime ناقص خالص، وtotalTime
موجود بس مش محسوب على الراحة. قبل كده كان سطر الراحة بيتضاف وtotalTime بيتشال، فالشيب
المليان كان الحاجة الوحيدة اللي بتشيل المعلومة.

    python3 tools/restcheck.py
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACTS_MIN = re.compile(r'<ul class="facts">\s*<li><b><bdi>(\d+)</bdi></b><span>(?:دقيقة|دقائق)</span>')
TOTAL = re.compile(r'"totalTime":"PT(\d+)M"')


def recipe_ld(s):
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            d = json.loads(block)
        except Exception:
            continue
        for node in d.get("@graph") or [d]:
            if isinstance(node, dict) and node.get("@type") == "Recipe":
                return node
    return None


def selftest():
    """التعميم اللي بيعدّ الانتظار مرتين لازم يفشل، والانتظار المتتابع لازم يتجمع."""
    ok = True
    if rest.total_minutes("qursan", 100) != 100:
        print("FAIL selftest: an overlapping wait was added to the total (got %r, expected 100)"
              % rest.total_minutes("qursan", 100))
        ok = False
    seq = next((k for k in rest.REST if k not in getattr(rest, "REST_INSIDE", {})), None)
    if seq:
        base = 30
        if rest.total_minutes(seq, base) != base + rest.REST[seq][0]:
            print("FAIL selftest: a sequential wait did not add to the total for %s" % seq)
            ok = False
    if ok:
        print("selftest: an overlapping wait is not added, a sequential wait still adds")
    return ok


def main():
    fails, n = [], 0
    for p in sorted((ROOT / "r").glob("*/index.html")):
        rid = p.parent.name
        s = p.read_text(encoding="utf-8")
        lines = re.findall(r'<p class="rest-line">.*?</p>', s, re.S)
        if rid in getattr(rest, "REST_INSIDE", {}):
            # انتظار جوّه خطوة تانية: ممنوع شيب، والمجموع = زمن الشغل
            if lines:
                fails.append("%s: wait happens inside another step, so it must not carry a rest chip" % rid)
            continue
        if not lines:
            continue
        n += 1
        if len(lines) > 1:
            fails.append("%s: %d rest lines on the page" % (rid, len(lines)))
        m = FACTS_MIN.search(s)
        if not m:
            fails.append("%s: rest line but no visible minutes to add it to" % rid)
            continue
        active = int(m.group(1))
        want = rest.total_minutes(rid, active)
        if want is None:
            fails.append("%s: rest line but the page is not in the rest map, so the total cannot be derived" % rid)
            continue
        ld = recipe_ld(s)
        if not ld:
            fails.append("%s: no Recipe JSON-LD" % rid)
            continue
        got = ld.get("totalTime")
        if not got:
            fails.append("%s: rest line but Recipe totalTime is missing (expected PT%dM = %d + %d)"
                         % (rid, want, active, want - active))
            continue
        mo = TOTAL.fullmatch('"totalTime":"%s"' % got) if isinstance(got, str) else None
        if not mo:
            fails.append("%s: Recipe totalTime is %r, not a PT<n>M duration" % (rid, got))
            continue
        if int(mo.group(1)) != want:
            fails.append("%s: Recipe totalTime PT%sM does not include the rest (expected PT%dM = %d + %d)"
                         % (rid, mo.group(1), want, active, want - active))
    if not selftest():
        fails.append("restcheck selftest failed")
    for f in fails:
        print("FAIL rest: %s" % f)
    print("restcheck: %d page(s) with a rest line checked, %d failure(s)" % (n, len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
