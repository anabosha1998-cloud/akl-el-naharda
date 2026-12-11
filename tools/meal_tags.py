#!/usr/bin/env python3
"""Which dishes may be suggested for which meal, kept in data.js and applied on every publish.

The planner fills blank slots from the «فطار» / «غدا» / «عشاء» tags. Those tags were added over time
and a few dishes carried a meal tag they do not belong to (a cucumber yogurt salad tagged فطار), so
this tool states the curation in one place instead of leaving it to whoever edits data.js next.

    python3 tools/meal_tags.py [--dry-run]
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "assets/data.js"

# a side or a soup is not a breakfast on its own
REMOVE = {
    "salat-zabadi-khiar": ["فطار"],
    "shorbet-cream-frakh": ["فطار"],
}
# Egyptian light dinners: eggs, foul, cheese-and-veg plates, fried veg, salads with bread
ADD = {
    "foul-bel-zait": ["عشاء"],
    "beid-basturma": ["عشاء"],
    "shakshuka": ["عشاء"],
    "omelet-bil-baqdounes": ["عشاء"],
    "salata-baladi": ["عشاء"],
    "eggplant-khal-w-toum": ["عشاء"],
    "hommos-tahina": ["عشاء"],
    "taameya": ["عشاء"],
}


def main():
    dry = "--dry-run" in sys.argv
    txt = DATA.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, end = json.JSONDecoder().raw_decode(txt[start:])
    by_id = {r["id"]: r for r in arr}
    changed = 0
    for rid, tags in REMOVE.items():
        rec = by_id.get(rid)
        if not rec:
            continue
        before = list(rec.get("tags") or [])
        rec["tags"] = [t for t in before if t not in tags]
        if rec["tags"] != before:
            changed += 1
            print("   - %s: %s" % (rid, ", ".join(tags)))
    for rid, tags in ADD.items():
        rec = by_id.get(rid)
        if not rec:
            continue
        before = list(rec.get("tags") or [])
        rec["tags"] = before + [t for t in tags if t not in before]
        if rec["tags"] != before:
            changed += 1
            print("   + %s: %s" % (rid, ", ".join(tags)))
    if changed and not dry:
        DATA.write_text(txt[:txt.index("window.RECIPES")] + "window.RECIPES = " +
                        json.dumps(arr, ensure_ascii=False, separators=(",", ":")) + txt[start + end:],
                        encoding="utf-8")
    counts = {}
    for rec in arr:
        for t in ("فطار", "غدا", "عشاء"):
            if t in (rec.get("tags") or []):
                counts[t] = counts.get(t, 0) + 1
    print("meal_tags: %d change(s)%s; pools %s" % (
        changed, " (dry run)" if dry else "", ", ".join("%s %d" % (k, v) for k, v in counts.items())))
    return 0


sys.exit(main())
