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


def page_failures(rid, s):
    """مشاكل صفحة واحدة: سطر الراحة مقابل totalTime المسنود."""
    fails = []
    lines = re.findall(r'<p class="rest-line">.*?</p>', s, re.S)
    if not lines:
        return fails
    if len(lines) > 1:
        fails.append("%s: %d rest lines on the page" % (rid, len(lines)))
    m = FACTS_MIN.search(s)
    if not m:
        fails.append("%s: rest line but no visible minutes to add it to" % rid)
        return fails
    active = int(m.group(1))
    want = rest.total_minutes(rid, active)
    if want is None:
        fails.append("%s: rest line but the page is not in the rest map, so the total cannot be derived" % rid)
        return fails
    ld = recipe_ld(s)
    if not ld:
        fails.append("%s: no Recipe JSON-LD" % rid)
        return fails
    got = ld.get("totalTime")
    if rest.rest_inside(rid):
        if got != "PT%dM" % active:
            fails.append("%s: the rest happens inside an already-timed step (%s), so totalTime must be PT%dM, not %s"
                         % (rid, rest.REST_INSIDE.get(rid) or "spec", active, got))
        return fails
    if got != "PT%dM" % want:
        fails.append("%s: totalTime is %s, but the page's %d minutes plus its rest is PT%dM"
                     % (rid, got, active, want))
    return fails


def selftest():
    """راحة جوّه خطوة ماينفعش تتضاف، وراحة بعد الخطوات لازم تتضاف."""
    ok = True
    page = ('<ul class="facts"><li><b><bdi>100</bdi></b><span>دقيقة</span></li></ul>'
            '<p class="rest-line">+ نص ساعة راحة عجين</p>'
            '<script type="application/ld+json">{"@type":"Recipe","totalTime":"%s"}</script>')
    seq = page.replace("100</bdi>", "180</bdi>")
    cases = [("rest inside a timed step counted twice", "qursan", page % "PT130M", True),
             ("rest inside a timed step counted once", "qursan", page % "PT100M", False),
             ("a sequential wait still adds", "harees-saudi", seq % "PT900M", False),
             ("a sequential wait left out", "harees-saudi", seq % "PT180M", True)]
    for name, rid, txt, should_fail in cases:
        got = page_failures(rid, txt)
        failed = bool(got)
        print("%s (%s): %s" % ("PASS" if failed == should_fail else "FAIL", name,
                               got[0] if got else "no failure"))
        ok = ok and failed == should_fail
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    fails, n = [], 0
    for p in sorted((ROOT / "r").glob("*/index.html")):
        rid = p.parent.name
        s = p.read_text(encoding="utf-8")
        if not re.search(r'<p class="rest-line">', s):
            continue
        n += 1
        fails.extend(page_failures(rid, s))
    print("restcheck: %d page(s) with a rest line, %d failure(s)" % (n, len(fails)))
    for f in fails:
        print("FAIL: %s" % f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
