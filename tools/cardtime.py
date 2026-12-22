#!/usr/bin/env python3
"""يحط نص وقت الكارت في data.js: الوقت الكلي (شغل + انتظار) لكل وصفة.

الكارت بيجاوب على «هتاخد مني قد إيه»، فبياخد الوقت الكلي من tools/rest.py. الصفحة
هي اللي بتفصّل الشغل عن الانتظار، فـdata.js بيفضل فيه `time` = وقت الشغل بس.

    python3 tools/cardtime.py           # فرق بس
    python3 tools/cardtime.py --write   # يكتب assets/data.js و docs/assets/data.js
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rest  # noqa: E402

WRITE = "--write" in sys.argv
CHANGED = []


def load(path):
    txt = path.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, end = json.JSONDecoder().raw_decode(txt[start:])
    return arr, txt[start + end:]


def dump(path, arr, tail):
    body = json.dumps(arr, ensure_ascii=False, separators=(",", ":"))
    path.write_text("window.RECIPES = " + body + tail, encoding="utf-8")


def main():
    recs, tail = load(ROOT / "assets" / "data.js")
    for r in recs:
        want = rest.card_time_text(r["id"], r.get("time"))
        if want and r.get("ctime") != want:
            CHANGED.append((r["id"], r.get("ctime"), want))
            r["ctime"] = want
        crest = rest.card_rest_text(r["id"])
        if crest:
            r["crest"] = crest
        elif "crest" in r:
            r.pop("crest")
    print("cardtime: %d record(s) changed" % len(CHANGED))
    for rid, old, new in CHANGED[:40]:
        print("  %s: %r -> %r" % (rid, old, new))
    if WRITE and CHANGED:
        dump(ROOT / "assets" / "data.js", recs, tail)
        d = ROOT / "docs" / "assets" / "data.js"
        if d.exists():
            dump(d, recs, tail)
        print("written: assets/data.js + docs/assets/data.js")


if __name__ == "__main__":
    main()
