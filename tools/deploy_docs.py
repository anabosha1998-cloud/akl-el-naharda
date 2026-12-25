#!/usr/bin/env python3
"""Publish only site files: mirror everything a visitor may load into docs/, and nothing else.

GitHub Pages serves the docs/ folder, so the build tools, the audit records and the two root scripts
stop being downloadable while every public URL keeps its exact path and bytes. The mirror is a byte
copy: same files, same names, same structure, so sitemap, canonical and share URLs cannot drift.

    python3 tools/deploy_docs.py [--dry-run] [--check]
    python3 tools/deploy_docs.py --selftest

--check verifies the mirror is already identical and prunes nothing (used by the gate). Identical
means both directions: a file published under docs/ that the tree does not have is served to the
reader all the same, so --check fails on it instead of only mentioning it.
"""
import filecmp
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
# never published: the tools, the private audit ledger, the build scripts and the repo's own files
# .github and .githooks are repo machinery: a workflow file and the pre-push hook must never be
# served as site files
# "specs" is build input, not a site file: a spec carries the recipe's raw material and must
# never be downloadable from the published site.
EXCLUDE_TOP = {".git", ".github", ".githooks", "docs", "tools", "audit", "node_modules", "specs"}
EXCLUDE_FILES = {"README.md", ".gitignore", ".nojekyll", "preflight.py", "prerender_search.js"}


def site_files(root=ROOT):
    out = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if rel.parts[0] in EXCLUDE_TOP:
            continue
        if len(rel.parts) == 1:
            if rel.name in EXCLUDE_FILES:
                continue
            if rel.suffix.lower() in (".py", ".js"):  # build scripts living at the root
                continue
        out.append(rel)
    return out


def mirror(root=ROOT, check=False, dry=False):
    out = root / "docs"
    want = set(site_files(root))
    copied = changed = pruned = 0

    have = {p.relative_to(out) for p in out.rglob("*") if p.is_file()} if out.exists() else set()
    have.discard(pathlib.Path(".nojekyll"))  # Pages needs it inside the served folder
    extra = sorted(have - want)
    for rel in extra:
        if check:
            print("docs: %s is published but not a site file" % rel)
        else:
            (out / rel).unlink()
            pruned += 1
    for rel in sorted(want):
        src, dst = root / rel, out / rel
        same = dst.exists() and filecmp.cmp(src, dst, shallow=False)
        if same:
            continue
        if check:
            print("docs: %s is missing or stale" % rel)
            changed += 1
            continue
        if not dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        copied += 1
    if not dry and not check:
        (out / ".nojekyll").write_text("", encoding="utf-8")
    if check:
        if changed or extra:
            print("docs mirror is out of date: %d file(s) (%d stale, %d published but not a site file)"
                  % (changed + len(extra), changed, len(extra)))
            return 1
        print("docs mirror: %d site file(s) identical to the tree" % len(want))
        return 0
    print("docs mirror: %d file(s) published, %d refreshed, %d removed%s"
          % (len(want), copied, pruned, " (dry run)" if dry else ""))
    return 0


def selftest():
    """Plant the defect the audit proved: files inside docs/ that the tree does not have.

    The old --check printed "published but not a site file" and returned 0 anyway, so the gate, the
    pre-push hook and publish.py all read a mirror carrying a page the tree never had as identical.
    """
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="deploy-docs-selftest-"))
    try:
        (tmp / "r" / "dish").mkdir(parents=True)
        (tmp / "index.html").write_text("home", encoding="utf-8")
        (tmp / "r" / "dish" / "index.html").write_text("dish", encoding="utf-8")
        (tmp / "tools").mkdir()
        (tmp / "tools" / "gate.py").write_text("# build tool, never served", encoding="utf-8")
        (tmp / "docs" / "r" / "dish").mkdir(parents=True)
        shutil.copy(tmp / "index.html", tmp / "docs" / "index.html")
        shutil.copy(tmp / "r" / "dish" / "index.html", tmp / "docs" / "r" / "dish" / "index.html")
        (tmp / "docs" / ".nojekyll").write_text("", encoding="utf-8")
        ok = True
        if mirror(tmp, check=True) != 0:
            print("selftest FAIL: an identical mirror was reported out of date")
            ok = False
        for rel in ("notes.txt", "r/retired-dish/index.html"):
            planted = tmp / "docs" / rel
            planted.parent.mkdir(parents=True, exist_ok=True)
            planted.write_text("not a site file", encoding="utf-8")
            if mirror(tmp, check=True) == 0:
                print("selftest FAIL: --check passed with docs/%s published" % rel)
                ok = False
            if mirror(tmp) != 0 or planted.exists():
                print("selftest FAIL: write mode did not prune docs/%s" % rel)
                ok = False
            if mirror(tmp, check=True) != 0:
                print("selftest FAIL: --check still fails after docs/%s was pruned" % rel)
                ok = False
        print("selftest:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if "--selftest" in sys.argv:
        return selftest()
    return mirror(ROOT, check="--check" in sys.argv, dry="--dry-run" in sys.argv)


sys.exit(main())
