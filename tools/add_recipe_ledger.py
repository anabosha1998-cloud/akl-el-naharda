#!/usr/bin/env python3
"""Add one batch's recipes to the private audit ledger, from the same spec gen.py builds pages from.

Each entry records three things the gate checks: the source url, the servings figure, and the
source's ingredient rows. Rows are keyed by the full ingredient name, because keying them by the
first word made «فلفل أسود حب» collide with «فلفل أحمر حار» and the ratio check read a false 8x.

A servings figure the source does not state is a derived one: pass "serves_basis" in the spec and
it is stored next to the number, so the ledger always shows which figures came from the source and
which were worked out from it.

    python3 tools/add_recipe_ledger.py /tmp/gen_batch.json [--dry-run]
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = ROOT / "audit"


def main():
    if len(sys.argv) < 2:
        print("usage: add_recipe_ledger.py <spec.json> [--dry-run]")
        return 2
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    dry = "--dry-run" in sys.argv
    files = {}
    for name in ("sources.json", "srcserves.json", "srcqty.json"):
        p = A / name
        files[name] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    added, skipped = [], []
    for r in spec:
        rid = r["id"]
        if rid in files["sources.json"]:
            skipped.append(rid)
            continue
        files["sources.json"][rid] = r["source"]
        basis = r.get("serves_basis")
        files["srcserves.json"][rid] = {"serves": r["serves"], "basis": basis} if basis else r["serves"]
        files["srcqty.json"][rid] = {"rows": [{"key": n, "src": q} for q, n, _ in r["ings"]]}
        added.append(rid + (" (serves derived)" if basis else ""))
    print("ledger: %d added%s, %d already there" % (len(added), " (dry run, not written)" if dry else "", len(skipped)))
    for a in added:
        print("   +", a)
    for s in skipped:
        print("   = already in the ledger:", s)
    if dry:
        return 0
    for name, d in files.items():
        (A / name).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ledger now: %d source(s), %d servings figure(s), %d row set(s)"
          % (len(files["sources.json"]), len(files["srcserves.json"]), len(files["srcqty.json"])))
    return 0


sys.exit(main())
