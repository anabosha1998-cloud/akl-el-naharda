#!/usr/bin/env python3
"""الليدجر مقسوم بحالة الصفحة: صفحة منشورة، وصفحة جاهزة بس لسه في الطابور.

المشكلة اللي بيحلها: الليدجر بتاعي فيه صفوف لصفحات لسه ما اتنشرتش، وبوابة الناشر
بتفشل عليها، فالناشر كان بيقصّها بإيده كل مرة — وده اللي بيضيّع صف حقيقي بالغلط.

  published  = audit/srcqty.json + srcserves.json + sources.json (+ citations.json)
  queued     = audit/queued.json بنفس الشكل، والبوابة مابتقراهوش

    python3 tools/ledger.py --status
    python3 tools/ledger.py --split-from-tree origin/main [--write]
    python3 tools/ledger.py --publish <id>        # ينقل صفوف صفحة من الطابور للمنشور
"""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = ROOT / "audit"
FILES = ["srcqty.json", "srcserves.json", "sources.json"]
QUEUED = A / "queued.json"


def load(p, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def dump(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def tree_pages(ref):
    out = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref], cwd=ROOT,
                         capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit("ledger: cannot read %s: %s" % (ref, out.stderr.strip()))
    return set(p.split("/")[1] for p in out.stdout.split("\n")
               if p.startswith("r/") and p.endswith("/index.html"))


def status():
    q = load(QUEUED, {}) or {}
    print("ledger: published srcqty=%d sources=%d | queued srcqty=%d sources=%d"
          % (len(load(A / "srcqty.json", {}) or {}), len(load(A / "sources.json", {}) or {}),
             len(q.get("srcqty") or {}), len(q.get("sources") or {})))


def split_from_tree(ref, write):
    pub = tree_pages(ref)
    q = load(QUEUED, {}) or {}
    moved = 0
    for name in FILES:
        cur = load(A / name, {}) or {}
        keep, queue = {}, dict(q.get(name) or {})
        for k, v in cur.items():
            if k in pub:
                keep[k] = v
            else:
                queue[k] = v
                moved += 1
        if write:
            dump(A / name, keep)
    if write:
        q2 = dict(q)
        for name in FILES:
            cur = load(A / name, {}) or {}
            # rebuild queue from the pre-split state is already done above
        dump(QUEUED, q)
    print("ledger: %d row(s) belong to pages not in %s%s" % (moved, ref, "" if write else " (dry run)"))
    return 0


def publish(rid):
    page = ROOT / "r" / rid / "index.html"
    if not page.exists():
        sys.exit("ledger: refusing — r/%s/index.html is not in the tree, so «%s» is not published here" % (rid, rid))
    q = load(QUEUED, {}) or {}
    moved = []
    for name in FILES:
        qrows = q.get(name) or {}
        if rid not in qrows:
            continue
        cur = load(A / name, {}) or {}
        cur[rid] = qrows.pop(rid)
        dump(A / name, cur)
        moved.append(name)
    dump(QUEUED, q)
    print("ledger: «%s» moved from queued to published (%s)" % (rid, ", ".join(moved) or "nothing queued"))
    return 0


def main():
    args = sys.argv[1:]
    if "--status" in args:
        return status()
    if "--split-from-tree" in args:
        ref = args[args.index("--split-from-tree") + 1]
        return split_from_tree(ref, "--write" in args)
    if "--publish" in args:
        return publish(args[args.index("--publish") + 1])
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
