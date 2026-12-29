#!/usr/bin/env python3
"""Regenerate the homepage's own numbers from assets/data.js.

Two things on the homepage were written by hand and drifted from the catalogue:
  * the section cards' «عدد الوصفات: N», which must be the count of recipes whose
    slug is that section;
  * the featured «أطباق بنحبها» cards, whose time and quantity must be the
    recipe's own time and serves.

Everything else on the page is left byte for byte. Idempotent: running it twice
changes nothing the second time.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "assets/data.js"
HOME = ROOT / "index.html"


def records(text):
    i = text.index("window.RECIPES")
    j = text.index("window.PANTRY")
    arr = text[i:j]
    out = []
    for m in re.finditer(r'\{"id":"', arr):
        a = m.start()
        depth = 0
        for k in range(a, len(arr)):
            if arr[k] == "{":
                depth += 1
            elif arr[k] == "}":
                depth -= 1
                if depth == 0:
                    out.append(json.loads(arr[a:k + 1]))
                    break
    return out


AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(n):
    """Western digits: the site writes every reader-facing number the same way."""
    return str(n)


def serve_text(s):
    if isinstance(s, int):
        return "الكمية: %d" % s
    return "الكمية: %s" % s


def main():
    recs = records(DATA.read_text(encoding="utf-8"))
    by_id = {r["id"]: r for r in recs}
    by_slug = {}
    for r in recs:
        by_slug[r["slug"]] = by_slug.get(r["slug"], 0) + 1

    home = HOME.read_text(encoding="utf-8")
    before = home
    changed = []

    # section cards: <a class="ccard" href="masry/" ...> ... <span class="ccount">عدد الوصفات: 94</span>
    def fix_section(m):
        block = m.group(0)
        slug = m.group(1).strip("/")
        n = by_slug.get(slug)
        if n is None:
            return block
        new = re.sub(r'(<span class="ccount">عدد الوصفات: )\d+(</span>)',
                     lambda mm: mm.group(1) + str(n) + mm.group(2), block, count=1)
        if new != block:
            changed.append("section:" + slug)
        return new

    home = re.sub(r'<a class="ccard" href="([a-z\-]+)/".*?</a>', fix_section, home, flags=re.S)

    # featured cards: <a class="rcard" href="./r/koshari/" ...> ... time ... quantity
    def fix_featured(m):
        block = m.group(0)
        rid = m.group(1)
        r = by_id.get(rid)
        if not r:
            return block
        new = re.sub(r'(<span>)[^<]*(</span>)', lambda mm: mm.group(1) + (r.get("ctime") or (str(r["time"]) + " دقيقة")) + mm.group(2), block, count=1)
        new = re.sub(r'(<span>)الكمية: [^<]*(</span>)', lambda mm: mm.group(1) + serve_text(r["serves"]) + mm.group(2), new, count=1)
        new = re.sub(r'(<span class="rcard-cuis">)[^<]*(</span>)', lambda mm: mm.group(1) + r["cname"] + mm.group(2), new, count=1)
        if new != block:
            changed.append("featured:" + rid)
        return new

    home = re.sub(r'<a class="rcard" href="\./r/([a-z0-9\-]+)/".*?</a>', fix_featured, home, flags=re.S)

    # the homepage total: computed from the catalogue every build, never written by hand
    total = len(recs)
    sections = len(re.findall(r'<a class="ccard" href="[a-z\-]+/"', home))
    # الأرقام في نص القارئ غربية في الموقع كله (زي الشيبات والكروت)، فالعدّاد كمان
    # «قسم» بيتصرّف مع العدد زي أي اسم في الموقع: 1 قسم، 2 قسمين، 3–10 أقسام، 11+ قسمًا
    if sections == 1:
        sw = "قسم"
    elif sections == 2:
        sw = "قسمين"
    elif 3 <= sections <= 10:
        sw = "أقسام"
    else:
        sw = "قسمًا"
    label = "%s وصفة في %s %s" % (total, sections, sw)
    if '<p class="htotal">' in home:
        new_home = re.sub(r'(<p class="htotal">)[^<]*(</p>)', lambda mm: mm.group(1) + label + mm.group(2), home, count=1)
        if new_home != home:
            changed.append("total")
        home = new_home
    else:
        anchor = '<p>أقسام كاملة، وكل قسم فيه وصفات بمقاديرها وخطواتها.</p>'
        if anchor in home:
            home = home.replace(anchor, anchor + '\n    <p class="htotal">' + label + '</p>', 1)
            changed.append("total:inserted")

    if home != before:
        HOME.write_text(home, encoding="utf-8")
        print("homefix: %d change(s): %s" % (len(changed), ", ".join(changed)))
    else:
        print("homefix: homepage already matches data.js")
    return 0


if __name__ == "__main__":
    sys.exit(main())
