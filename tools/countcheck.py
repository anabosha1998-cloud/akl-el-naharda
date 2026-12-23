#!/usr/bin/env python3
"""عدد المكوّنات في السطر المرئي لازم يطابق قاعدة العربي: 3–10 جمع، و11 وأكثر مفرد.

9 مكوّنات (مش 9 مكوّن)، 17 مكوّن (مش 17 مكوّنات). الفحص بيمشي على كل صفحة،
وفيه self-test بيزرع الحالتين الاتنين ويتأكد إن الفحص بيمسكهم.

    python3 tools/countcheck.py
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHIP = re.compile(r"<bdi>(\d+)</bdi></b><span>(مكوّنات|مكوّن)</span>")
LEAD = re.compile(r"·\s*(\d+)\s+(مكوّنات|مكوّن)<")


def word(n):
    return "مكوّنات" if 3 <= n <= 10 else "مكوّن"


def wrong_counts(html):
    out = []
    for n, w in CHIP.findall(html):
        if w != word(int(n)):
            out.append("%s %s (should be %s %s)" % (n, w, n, word(int(n))))
    for n, w in LEAD.findall(html):
        if w != word(int(n)):
            out.append("%s %s (should be %s %s)" % (n, w, n, word(int(n))))
    return out


def selftest():
    cases = {9: "مكوّنات", 10: "مكوّنات", 3: "مكوّنات", 11: "مكوّن", 17: "مكوّن"}
    bad = 0
    for n, want in cases.items():
        if word(n) != want:
            print("FAIL selftest: %d came out «%s», should be «%s»" % (n, word(n), want))
            bad += 1
    # الحالتين اللي اتزرعوا غلط لازم الفحص يمسكهم
    planted = ('<li><b><bdi>9</bdi></b><span>مكوّن</span></li>'
               '<p class="rlead">حجازي · سهل · 17 مكوّنات</p>')
    hits = wrong_counts(planted)
    if len(hits) != 2:
        print("FAIL selftest: planted wrong counts gave %d hit(s), expected 2" % len(hits))
        bad += 1
    clean = ('<li><b><bdi>9</bdi></b><span>مكوّنات</span></li>'
             '<p class="rlead">حجازي · سهل · 17 مكوّن</p>')
    if wrong_counts(clean):
        print("FAIL selftest: a clean page tripped: %r" % wrong_counts(clean))
        bad += 1
    if not bad:
        print("selftest: 3–10 takes «مكوّنات», 11+ takes «مكوّن», and both planted errors are caught")
    return bad == 0


def main():
    ok = selftest()
    fails, n = [], 0
    for page in sorted(ROOT.glob("r/*/index.html")):
        n += 1
        for w in wrong_counts(page.read_text(encoding="utf-8")):
            fails.append("%s: %s" % (page.parent.name, w))
    print("counts: %d page(s) checked, %d failure(s)" % (n, len(fails)))
    for f in fails:
        print("FAIL " + f)
    return 1 if (fails or not ok) else 0


if __name__ == "__main__":
    sys.exit(main())
