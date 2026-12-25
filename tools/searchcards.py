#!/usr/bin/env python3
"""كروت صفحة البحث بتتولد من assets/data.js، زي كروت الأقسام بالظبط.

الصفحة دي كروتها بتتكتب وقت بناء الدفعة، ومفيش حاجة كانت بتعيد بناءها، فكانت بتفضل
بالوقت القديم وسطر الانتظار الناقص بعد أي تعديل في data.js. الصفحة والكارت بيقولوا
حاجتين مختلفين للزائر، وده اللي الفحص مسكه.

    python3 tools/searchcards.py           # فرق بس
    python3 tools/searchcards.py --write    # يكتب search/index.html و docs/search/index.html
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
META = re.compile(r'(<span class="rcard-meta">)(.*?)(</span>\s*<span class="rcard-cuis">)', re.S)


def records():
    txt = (ROOT / "assets" / "data.js").read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, _ = json.JSONDecoder().raw_decode(txt[start:])
    return {r["id"]: r for r in arr}


def want_meta(rec):
    bits = ['<span>⏱ %s</span>' % (rec.get("ctime") or "%s دقيقة" % rec.get("time"))]
    crest = rec.get("crest")
    if crest:
        bits.append("<span>%s</span>" % crest)
    return "".join(bits)


def main():
    by_id = records()
    changed = 0
    total = 0
    for rel in ("search/index.html", "docs/search/index.html"):
        p = ROOT / rel
        if not p.exists():
            continue
        h = p.read_text(encoding="utf-8")

        def fix(m):
            nonlocal changed, total
            block = m.group(0)
            idm = re.search(r'data-id="([^"]+)"', block)
            if not idm:
                return block
            rid = idm.group(1)
            rec = by_id.get(rid)
            if not rec:
                return block
            total += 1
            mm = META.search(block)
            if not mm:
                return block
            new = block[:mm.start(2)] + want_meta(rec) + block[mm.end(2):]
            if new != block:
                changed += 1
            return new

        # كل كارت: من <div class="rcard-wrap" data-id="..."> لحد قفلة الكارت
        h2 = re.sub(r'<div class="rcard-wrap" data-id="[^"]+">.*?</div>', fix, h, flags=re.S)
        if WRITE and h2 != h:
            p.write_text(h2, encoding="utf-8")
    print("searchcards: %d card(s) checked, %d changed" % (total, changed))


if __name__ == "__main__":
    main()
