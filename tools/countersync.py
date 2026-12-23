#!/usr/bin/env python3
"""كل رقم منشور لعدد الوصفات بيتولّد من data.js، مش من نص قديم.

بيغطي: الصفحة الرئيسية، وصف كل قسم (الميتا والـog والـtwitter والـJSON-LD)، وصفحة البحث.
`--check` بيفشل لو رقم منشور مش مطابق، و`--write` بيصلّحه.
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
NUM = re.compile(r"(?<!\d)(\d+)(?=\s*وصف(?:ة|ات))")


def records():
    raw = (ROOT / "assets" / "data.js").read_text(encoding="utf-8")
    a = raw.index("[")
    return json.JSONDecoder().raw_decode(raw[a:])[0]


def fix(path, want):
    if not path.exists():
        return []
    t = path.read_text(encoding="utf-8")
    seen = []

    def sub(m):
        seen.append((m.group(1), want))
        return str(want)

    new = NUM.sub(sub, t)
    changed = new != t
    if changed and WRITE:
        path.write_text(new, encoding="utf-8")
    return [s for s in seen if s[0] != str(want)] if changed else []


WORD = re.compile(r"(\d+)(\s*)(مكوّنات|مكوّن)(?![\u0621-\u064a])")


def recipe_fix(page):
    """عدّاد المقادير المنشور في صفحة وصفة: الليد لاين، الشريحة، الميتا، ووصف JSON-LD.

    الرقم الحقيقي هو عدد صفوف <ul class="ings"> في الصفحة نفسها، مش رقم محفوظ في مكان تاني.
    ده اللي فات قبل كده: الصفحة بقت 8 صفوف وأربع مواضع فيها لسه بتقول 7.
    """
    html = page.read_text(encoding="utf-8")
    m = re.search(r'<ul class="ings">(.*?)</ul>', html, re.S)
    if not m:
        return []
    n = len(re.findall(r"<li[^>]*>", m.group(1)))
    # القاعدة العربية: 3–10 جمع (مكوّنات)، و11 وأكثر مفرد منصوب (مكوّن). 1 و2 مش بيتمسكوا هنا.
    word = "مكوّنات" if 3 <= n <= 10 else "مكوّن"
    seen = []

    def sub(mm):
        seen.append(("%s %s" % (mm.group(1), mm.group(3)), "%d %s" % (n, word)))
        return "%d%s%s" % (n, mm.group(2), word)

    new = WORD.sub(sub, html)
    # الشريحة: الرقم والكلمة بين تاجز، فمفيش مسافة والنمط فوق ما بيمسكها
    chip = re.compile(r"<bdi>(\d+)</bdi></b><span>(مكوّنات|مكوّن)</span>")
    cm = chip.search(new)
    if cm:
        seen.append(("chip %s %s" % (cm.group(1), cm.group(2)), "%d %s" % (n, word)))
        new = chip.sub(lambda mm: "<bdi>%d</bdi></b><span>%s</span>" % (n, word), new)
    if new == html:
        return []
    if WRITE:
        page.write_text(new, encoding="utf-8")
    return [(page.parent.name, a, b) for a, b in seen if a != b]


def main():
    recs = records()
    total = len(recs)
    bad = []
    home = ROOT / "index.html"
    bad += [("index", a, b) for a, b in fix(home, total)]
    bad += [("search", a, b) for a, b in fix(ROOT / "search" / "index.html", total)]
    for slug in sorted({r.get("slug") for r in recs if r.get("slug")}):
        n = sum(1 for r in recs if r.get("slug") == slug)
        bad += [(slug, a, b) for a, b in fix(ROOT / slug / "index.html", n)]
    rbad = []
    for page in sorted((ROOT / "r").glob("*/index.html")):
        rbad += recipe_fix(page)
    print("counters: %d recipe(s) in data.js, %d published number(s) differ" % (total, len(bad)))
    print("counters: %d published ingredient count(s) stale" % len(rbad))
    for where, a, b in rbad[:6]:
        print("   - %s: %s -> %s" % (where, a, b))
    bad += rbad
    for where, a, b in bad[:6]:
        print("   - %s: %s -> %s" % (where, a, b))
    if WRITE:
        return 0
    if bad:
        print("counters: run python3 tools/countersync.py --write")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
