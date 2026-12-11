#!/usr/bin/env python3
"""Remove one entry from the private audit ledger, by its exact id, with the counts printed first.

Deleting by pattern is how a live entry got removed by accident. This refuses anything but an
exact id, shows what each file holds for it, and only then removes it.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = ["sources.json", "srcqty.json", "srcserves.json", "audit-verdicts.json"]


def main():
    if "--id" not in sys.argv:
        print("usage: audit_del.py --id <exact-id> [--yes] [--dry-run]")
        return 2
    pid = sys.argv[sys.argv.index("--id") + 1]
    if not pid or "/" in pid or "*" in pid:
        print("audit_del: refusing «%s» — pass one exact id" % pid)
        return 2
    found = {}
    for name in FILES:
        p = ROOT / "audit" / name
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if pid in d:
            found[name] = d[pid]
    if not found:
        print("audit_del: %s is not in any ledger file, nothing to do" % pid)
        return 0
    print("audit_del: about to remove «%s» from %d file(s):" % (pid, len(found)))
    for name, val in found.items():
        shown = json.dumps(val, ensure_ascii=False)
        print("  %-20s %s" % (name, shown[:160] + ("..." if len(shown) > 160 else "")))
    if "--yes" not in sys.argv:
        print("audit_del: dry run, nothing removed. Re-run with --yes to remove it.")
        return 0
    for name in found:
        p = ROOT / "audit" / name
        d = json.loads(p.read_text(encoding="utf-8"))
        d.pop(pid, None)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("audit_del: removed %s from %s" % (pid, ", ".join(sorted(found))))
    return 0


sys.exit(main())
