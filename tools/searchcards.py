#!/usr/bin/env python3
"""كروت صفحة البحث بتتولد من assets/data.js، زي كروت الأقسام بالظبط.

الصفحة دي كروتها بتتكتب وقت بناء الدفعة، ومفيش حاجة كانت بتعيد بناءها، فكانت بتفضل
بالوقت القديم وسطر الانتظار الناقص بعد أي تعديل في data.js. الصفحة والكارت بيقولوا
حاجتين مختلفين للزائر، وده اللي الفحص مسكه.

    python3 tools/searchcards.py           # فرق بس
    python3 tools/searchcards.py --write    # يكتب search/index.html و docs/search/index.html
    python3 tools/searchcards.py --check    # كل وصفة في data.js لها كارت واحد هنا، ومفيش كارت لوصفة مش موجودة
    python3 tools/searchcards.py --selftest # يمسح كارت ويتأكد إن الفحص بيمسكه
"""
import json
import pathlib
import re
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from relate import mins_txt   # قاعدة الجمع واحدة في الموقع كله

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
META = re.compile(r'(<span class="rcard-meta">)(.*?)(</span>\s*<span class="rcard-cuis">)', re.S)
CARD = re.compile(r'<div class="rcard-wrap" data-id="([^"]+)">')


def records():
    txt = (ROOT / "assets" / "data.js").read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, _ = json.JSONDecoder().raw_decode(txt[start:])
    return {r["id"]: r for r in arr}


def want_meta(rec):
    _m = rec.get("ctime") or "%s دقيقة" % rec.get("time")
    bits = ['<span>⏱ %s</span>' % mins_txt(_m)]
    crest = rec.get("crest")
    if crest:
        bits.append("<span>%s</span>" % crest)
    return "".join(bits)


def card_ids(path):
    if not path.exists():
        return None
    return CARD.findall(path.read_text(encoding="utf-8"))


def check_page(path, by_id):
    """كل وصفة في data.js لها كارت واحد هنا بالظبط، ومفيش كارت لوصفة اتشالت.

    الصفحة بتتولد من data.js، فمفيش سبب إن كارت يغيب أو يتكرر. الفحص ده اللي كان ناقص:
    مسح كارت الكشري من search/index.html كان بيعدي البوابة كلها.
    """
    ids = card_ids(path)
    if ids is None:
        print("FAIL: %s does not exist" % path)
        return 1
    missing = [i for i in by_id if i not in ids]
    extra = [i for i in ids if i not in by_id]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if missing or extra or dup:
        print("FAIL: %s carries %d card(s) for %d recipe(s) in data.js" % (path, len(ids), len(by_id)))
        for i in missing[:5]:
            print("FAIL:   no card for %s" % i)
        for i in extra[:5]:
            print("FAIL:   card for %s, not in data.js" % i)
        for i in dup[:5]:
            print("FAIL:   %d cards for %s" % (ids.count(i), i))
        return 1
    print("searchcards: %d card(s) for %d recipe(s) in %s" % (len(ids), len(by_id), path))
    return 0


def check():
    by_id = records()
    rc = 0
    for rel in ("search/index.html", "docs/search/index.html"):
        p = ROOT / rel
        if p.exists():
            rc |= check_page(p, by_id)
    return rc


def selftest():
    """يزرع العيب اللي عدى البوابة: كارت وصفة متمسوح من الصفحة."""
    src = ROOT / "search" / "index.html"
    if not src.exists():
        print("selftest: search/index.html is not in this tree")
        return 2
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="searchcards-selftest-"))
    try:
        by_id = records()
        rid = next(iter(by_id))
        text = src.read_text(encoding="utf-8")
        page = tmp / "index.html"
        ok = True
        page.write_text(text, encoding="utf-8")
        if check_page(page, by_id) != 0:
            print("selftest FAIL: an intact page was reported short")
            ok = False
        gone = text.replace('<div class="rcard-wrap" data-id="%s">' % rid, '<div class="rcard-wrap">', 1)
        if gone == text:
            print("selftest: could not find the %s card to remove" % rid)
            return 2
        page.write_text(gone, encoding="utf-8")
        if check_page(page, by_id) == 0:
            print("selftest FAIL: a page missing the %s card passed the check" % rid)
            ok = False
        print("selftest:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if "--check" in sys.argv:
        return check()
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
