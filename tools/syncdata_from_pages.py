#!/usr/bin/env python3
"""يزامن نصوص data.js مع صفحات الوصفات نفسها — مولّد، مش استبدال نصي.

الصفحة هي اللي القارئ بيشوفها، فمصدر النص هو الصفحة. السكربت بيقرا الصفحة، وبيحمّل data.js كـJSON،
وبيغيّر الحقول اللي مختلفة بس (ings/steps/tip)، وبيعيد كتابة الملفين assets/data.js وdocs/assets/data.js
بنفس تنسيق الكتالوج. بيطبع فرق سجل بسجل: السجل، الحقل، النص القديم، النص الجديد.

    python3 tools/syncdata_from_pages.py            # فرق بس، من غير كتابة
    python3 tools/syncdata_from_pages.py --write    # يكتب الملفين
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for i, a in enumerate(sys.argv):
    if a == "--root" and i + 1 < len(sys.argv):
        ROOT = pathlib.Path(sys.argv[i + 1]).resolve()
WRITE = "--write" in sys.argv
CHECK = "--check" in sys.argv
WITH_TIME = "--with-time" in sys.argv
IDS = set()
if "--ids" in sys.argv:
    IDS = set(sys.argv[sys.argv.index("--ids") + 1].split(","))


def load(path):
    txt = path.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, end = json.JSONDecoder().raw_decode(txt[start:])
    return arr, txt[start + end:]


def ings_from_html(h):
    """صفوف المقادير من HTML الصفحة. <li> ممكن يكون عليه attributes، فممنوع "<li>" حرفي."""
    ings = []
    for m in re.finditer(r'<li[^>]*><span class="ing-q"><bdi>(.*?)</bdi></span> <span class="ing-n">(.*?)</span>'
                         r'(?:<em class="ing-sub">(.*?)</em>)?</li>', h, re.S):
        q, n, sub = m.group(1).strip(), m.group(2).strip(), (m.group(3) or "").strip()
        ings.append(("%s %s%s" % (q, n, (" " + sub) if sub else "")).strip())
    return ings


def steps_from_html(h):
    mo = re.search(r'<ol class="steps">(.*?)</ol>', h, re.S)
    if not mo:
        return []
    return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip()
            for x in re.findall(r"<li[^>]*>(.*?)</li>", mo.group(1), re.S)]


def page_text(rid):
    p = ROOT / "r" / rid / "index.html"
    if not p.exists():
        return None
    h = p.read_text(encoding="utf-8")
    ings = ings_from_html(h)
    steps = steps_from_html(h)
    mins = re.search(r'<b><bdi>(\d+)</bdi></b><span>دقيقة</span>', h)
    tp = re.search(r'<section class="tip"[^>]*>(.*?)</section>', h, re.S)
    tip = ""
    if tp:
        tip = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", tp.group(1))).strip()
        tip = re.sub(r"^نصيحة المطبخ\s*", "", tip)
    return ings, steps, tip, (int(mins.group(1)) if mins else None)


def main():
    data = ROOT / "assets" / "data.js"
    arr, tail = load(data)
    diffs = []
    for rec in arr:
        if IDS and rec["id"] not in IDS:
            continue
        f = page_text(rec["id"])
        if not f:
            continue
        ings, steps, tip, mins = f
        if not ings or not steps:
            print("skip %s: empty extraction from page" % rec["id"])
            continue
        if rec.get("ings") != ings and "--with-ings" in sys.argv:
            diffs.append((rec["id"], "ings", rec.get("ings"), ings))
            rec["ings"] = ings
        if rec.get("steps") != steps:
            diffs.append((rec["id"], "steps", rec.get("steps"), steps))
            rec["steps"] = steps
        if WITH_TIME and mins and rec.get("time") != mins:
            diffs.append((rec["id"], "time", rec.get("time"), mins))
            rec["time"] = mins
        if (rec.get("tip") or "") != tip:
            diffs.append((rec["id"], "tip", rec.get("tip"), tip))
            rec["tip"] = tip

    print("records compared:", len(arr))
    print("fields differing:", len(diffs))
    print("records differing:", len({d[0] for d in diffs}))
    for rid, field, old, new in diffs:
        print("\n--- %s . %s" % (rid, field))
        if isinstance(old, list):
            for i, (a, b) in enumerate(zip(old, new)):
                if a != b:
                    print("   OLD[%d]: %s" % (i, a))
                    print("   NEW[%d]: %s" % (i, b))
            if len(old) != len(new):
                print("   LENGTH %d -> %d" % (len(old), len(new)))
        else:
            print("   OLD: %s" % old)
            print("   NEW: %s" % new)

    if CHECK:
        if diffs:
            print("syncdata: %d field(s) in %d record(s) differ between the pages and data.js - "
                  "run: python3 tools/syncdata_from_pages.py --write" % (len(diffs), len({d[0] for d in diffs})))
            return 1
        print("syncdata: data.js matches the pages (%d records)" % len(arr))
        return 0
    if not WRITE:
        print("\n(dry run: nothing written)")
        return 0
    body = "window.RECIPES = " + json.dumps(arr, ensure_ascii=False, separators=(",", ":")) + tail
    for target in (ROOT / "assets" / "data.js", ROOT / "docs" / "assets" / "data.js"):
        target.write_text(body, encoding="utf-8")
        print("written:", target.relative_to(ROOT), len(body), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
