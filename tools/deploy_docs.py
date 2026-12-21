#!/usr/bin/env python3
"""Publish only site files: mirror everything a visitor may load into docs/, and nothing else.

GitHub Pages serves the docs/ folder, so the build tools, the audit records and the two root scripts
stop being downloadable while every public URL keeps its exact path and bytes. The mirror is a byte
copy: same files, same names, same structure, so sitemap, canonical and share URLs cannot drift.

    python3 tools/deploy_docs.py [--dry-run] [--check]

--check verifies the mirror is already identical and prunes nothing (used by the gate).
"""
import filecmp
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
# never published: the tools, the private audit ledger, the build scripts and the repo's own files
# .github and .githooks are repo machinery: a workflow file and the pre-push hook must never be
# served as site files
# "specs" is build input, not a site file: a spec carries the recipe's raw material and must
# never be downloadable from the published site.
EXCLUDE_TOP = {".git", ".github", ".githooks", "docs", "tools", "audit", "node_modules", "specs"}
EXCLUDE_FILES = {"README.md", ".gitignore", ".nojekyll", "preflight.py", "prerender_search.js"}


def site_files():
    out = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if rel.parts[0] in EXCLUDE_TOP:
            continue
        if len(rel.parts) == 1:
            if rel.name in EXCLUDE_FILES:
                continue
            if rel.suffix.lower() in (".py", ".js"):  # build scripts living at the root
                continue
        out.append(rel)
    return out


def main():
    dry = "--dry-run" in sys.argv
    check = "--check" in sys.argv
    want = set(site_files())
    copied = changed = pruned = 0

    have = {p.relative_to(OUT) for p in OUT.rglob("*") if p.is_file()} if OUT.exists() else set()
    have.discard(pathlib.Path(".nojekyll"))  # Pages needs it inside the served folder
    for rel in sorted(have - want):
        if check:
            print("docs: %s is published but not a site file" % rel)
        else:
            (OUT / rel).unlink()
            pruned += 1
    for rel in sorted(want):
        src, dst = ROOT / rel, OUT / rel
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
        (OUT / ".nojekyll").write_text("", encoding="utf-8")
    if check:
        if changed or pruned:
            print("docs mirror is out of date: %d file(s)" % (changed + pruned))
            return 1
        print("docs mirror: %d site file(s) identical to the tree" % len(want))
        return 0
    print("docs mirror: %d file(s) published, %d refreshed, %d removed%s"
          % (len(want), copied, pruned, " (dry run)" if dry else ""))
    return 0


sys.exit(main())
