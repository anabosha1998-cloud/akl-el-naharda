#!/usr/bin/env python3
"""Copy the private audit ledger to a backup outside git, after every publish.

The ledger is the only record of where each quantity came from, and it is deliberately not in
git. tools/publish.py runs this at the end, so the backup is always as new as the last publish.
"""
import datetime, pathlib, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "audit"
DEST = pathlib.Path.home() / "audit-backups"


def main():
    if "--list" in sys.argv:
        for d in sorted(DEST.glob("2*")):
            print(d.name, "files:", len(list(d.glob("*.json"))))
        return 0
    if not SRC.exists():
        print("audit_backup: no audit/ directory, nothing to copy")
        return 0
    DEST.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    out = DEST / stamp
    shutil.copytree(SRC, out)
    for old in sorted(DEST.glob("2*"))[:-20]:
        shutil.rmtree(old, ignore_errors=True)
    print("audit_backup: %d file(s) -> %s (keeping the last 20 snapshots)" % (len(list(out.glob("*"))), out))
    return 0


sys.exit(main())
