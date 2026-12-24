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
    """Moves every row whose page is not in <ref> into the queue file.

    The queue is built first and written once at the end: an earlier version rebuilt it and then
    wrote the untouched copy, which lost rows silently. selftest() now proves the row survives.
    """
    pub = tree_pages(ref)
    q = dict(load(QUEUED, {}) or {})
    moved = 0
    new_published = {}
    for name in FILES:
        cur = load(A / name, {}) or {}
        queue = dict(q.get(name) or {})
        keep = {}
        for k, v in cur.items():
            if k in pub:
                keep[k] = v
            else:
                queue[k] = v
                moved += 1
        new_published[name] = keep
        q[name] = queue
    if write:
        for name, keep in new_published.items():
            dump(A / name, keep)
        dump(QUEUED, q)
    print("ledger: %d row(s) belong to pages not in %s%s" % (moved, ref, "" if write else " (dry run)"))
    return 0


def selftest():
    """Split a fixture with one published page and one queued page; the queued row must survive."""
    import tempfile, shutil
    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        (tmp / "audit").mkdir()
        (tmp / "r" / "live-page").mkdir(parents=True)
        (tmp / "r" / "live-page" / "index.html").write_text("<h1>x</h1>", encoding="utf-8")
        (tmp / "audit" / "srcqty.json").write_text(json.dumps({
            "live-page": {"rows": [{"key": "ملح", "src": "1"}]},
            "queued-page": {"rows": [{"key": "سكر", "src": "2"}]}}), encoding="utf-8")
        (tmp / "audit" / "srcserves.json").write_text("{}", encoding="utf-8")
        (tmp / "audit" / "sources.json").write_text(json.dumps({
            "live-page": "https://x/1", "queued-page": "https://x/2"}), encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=tmp, check=False)
        subprocess.run(["git", "add", "-A"], cwd=tmp, check=False)
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"], cwd=tmp, check=False)
        global ROOT, A, QUEUED
        ROOT, A, QUEUED = tmp, tmp / "audit", tmp / "audit" / "queued.json"
        split_from_tree("HEAD", True)
        q = json.loads(QUEUED.read_text(encoding="utf-8"))
        pub = json.loads((A / "srcqty.json").read_text(encoding="utf-8"))
        ok = ("queued-page" in (q.get("srcqty.json") or {}) and "queued-page" not in pub
              and "live-page" in pub)
        if not ok:
            print("FAIL selftest: the split lost the queued row (queue=%r, published=%r)"
                  % (q.get("srcqty.json"), list(pub)))
        else:
            print("selftest: the split keeps the queued row in the queue and the published row in place")
        return ok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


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
    if "--selftest" in args:
        return 0 if selftest() else 1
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
