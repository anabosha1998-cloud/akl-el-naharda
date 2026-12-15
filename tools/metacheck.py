#!/usr/bin/env python3
"""يفشل لو عدّاد في وسم وصفة/قسم ما طابقش عدد الـItemList، أو لو recipeCuisine قال اسم قسم مش مطبخ.

المراجعة (15 ديسمبر 2026): /iraqi/ كان بيقول ١٠ في الوصفات والصحيح ١٤، و/تراثي/ ٦ والصحيح ١٠،
و٤ صفحات كان recipeCuisine فيها «تراثي» بدل مطبخ الطبق. الفحص بيمنع النوعين من تاني.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for i, a in enumerate(sys.argv):
    if a == "--root" and i + 1 < len(sys.argv):
        ROOT = pathlib.Path(sys.argv[i + 1]).resolve()

SECTION_LABELS = {"تراثي"}
DESC = re.compile(r'(?:name="description"|property="og:description"|name="twitter:description") content="([^"]*)"')
COUNT = re.compile(r'(\d+)\s+وصفا')


def check(root=None):
    root = root or ROOT
    fails = []
    hubs = 0
    for p in sorted(root.glob("*/index.html")):
        h = p.read_text(encoding="utf-8")
        m = re.search(r'"@type":"ItemList".*?"numberOfItems":(\d+)', h, re.S)
        if not m:
            continue
        hubs += 1
        want = int(m.group(1))
        for desc in DESC.findall(h):
            for num in COUNT.findall(desc):
                if int(num) != want:
                    fails.append((p.parent.name, "description says %s recipes, ItemList says %d" % (num, want)))
    pages = 0
    for p in sorted((root / "r").glob("*/index.html")):
        h = p.read_text(encoding="utf-8")
        m = re.search(r'"recipeCuisine":"([^"]*)"', h)
        if not m:
            continue
        pages += 1
        c = m.group(1)
        if c in SECTION_LABELS:
            fails.append((p.parent.name, "recipeCuisine is a section label («%s») not a cuisine" % c))
    try:
        want_map = json.loads((root / "audit" / "recipe-cuisine.json").read_text(encoding="utf-8"))["entries"]
    except Exception:
        want_map = {}
    for rid, cuisine in want_map.items():
        p = root / "r" / rid / "index.html"
        if not p.exists():
            continue
        m = re.search(r'"recipeCuisine":"([^"]*)"', p.read_text(encoding="utf-8"))
        if not m or m.group(1) != cuisine:
            fails.append((rid, "recipeCuisine should be %s" % cuisine))

    home = root / "index.html"
    if home.exists():
        h = home.read_text(encoding="utf-8")
        for m in re.finditer(r'<a class="ccard" href="([a-z-]+)/".*?<span class="ccount">[^<]*?:\s*(\d+)</span>', h, re.S):
            sec, shown = m.group(1), int(m.group(2))
            hp = root / sec / "index.html"
            if not hp.exists():
                continue
            mm = re.search(r'"@type":"ItemList".*?"numberOfItems":(\d+)', hp.read_text(encoding="utf-8"), re.S)
            if mm and int(mm.group(1)) != shown:
                fails.append((sec, "home card says %d recipes, hub ItemList says %s" % (shown, mm.group(1))))
    for p2 in sorted(root.glob("*/index.html")) + sorted((root / "r").glob("*/index.html")):
        t2 = p2.read_text(encoding="utf-8")
        if ">تراثي<" in t2 or "تراثي ·" in t2:
            fails.append((p2.parent.name, "bare section label «تراثي» instead of «أكلات تراثية»"))
    return hubs, pages, fails


def main():
    hubs, pages, fails = check()
    for rid, why in fails[:20]:
        print("FAIL %-30s %s" % (rid, why))
    print("metacheck: %d hub(s), %d recipe page(s), %d failure(s)" % (hubs, pages, len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
