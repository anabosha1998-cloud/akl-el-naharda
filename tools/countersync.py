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
    print("counters: %d recipe(s) in data.js, %d published number(s) differ" % (total, len(bad)))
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
