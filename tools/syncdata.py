#!/usr/bin/env python3
"""Refresh data.js records from a spec, for a recipe that is already on the site.

gen.py only adds new records; an intentional rebuild (gen.py <spec> --update) needs data.js to
follow the edited spec. This replaces the matching records in place, keeping data.js compact.

    python3 tools/syncdata.py /tmp/gen_batch.json
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "assets/data.js"


def main():
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    txt = DATA.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, end = json.JSONDecoder().raw_decode(txt[start:])
    by_id = {r["id"]: r for r in arr}
    changed = 0
    for rec in spec:
        cur = by_id.get(rec["id"])
        if not cur:
            print("syncdata: %s is not in data.js (a new batch belongs to gen.py)" % rec["id"])
            continue
        cur["ings"] = [[q, n] for q, n, _ in rec["ings"]]
        cur["steps"] = rec["steps"]
        cur["tip"] = rec["tip"]
        cur["time"] = rec["time"]
        cur["serves"] = rec["serves"]
        changed += 1
    DATA.write_text(txt[:txt.index("window.RECIPES")] + "window.RECIPES = " +
                    json.dumps(arr, ensure_ascii=False, separators=(",", ":")) + txt[start + end:],
                    encoding="utf-8")
    print("syncdata: %d record(s) refreshed, %d in data.js" % (changed, len(arr)))
    return 0


sys.exit(main())
