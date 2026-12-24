#!/usr/bin/env python3
"""An aliased page must not declare its own Recipe.

/r/hummus/ is a noindex alias canonicalised to /r/hommos-tahina/. Leaving a full Recipe graph on it
means two pages claim the same dish with different numbers. On any page whose canonical points
somewhere else, the Recipe node is removed from the JSON-LD graph (WebPage and BreadcrumbList stay,
with their @id on the canonical URL).

The docs/ mirror is not part of the tree this walks. It is a byte copy of the published pages, and
its pages carry the same canonical, so a walk that reached into docs/ treated every mirror page as an
alias and stripped its Recipe node too - 501 mirror pages went to 0 while the root pages were fine.
deploy_docs.py re-copies later in publish.py, which is the only reason the site survived that.

    python3 tools/fix_alias_recipe.py [--dry-run]
    python3 tools/fix_alias_recipe.py --selftest
"""
import json, pathlib, re, shutil, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
# docs/ is the published mirror, and tools/, audit/ and specs/ are not pages at all
EXCLUDE_TOP = {".git", ".github", ".githooks", "docs", "tools", "audit", "specs", "node_modules"}
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)


def pages(root=ROOT):
    """Every page in the tree, never one under a folder that is not the tree (the mirror above all)."""
    mirror = (root / "docs").resolve()
    for page in sorted(root.rglob("*/index.html")) + sorted(root.glob("index.html")):
        rel = page.relative_to(root)
        if rel.parts[0] in EXCLUDE_TOP:
            continue
        if mirror == page.resolve() or mirror in page.resolve().parents:
            continue
        yield page


def main(root=ROOT, dry=False):
    done = []
    for page in pages(root):
        txt = page.read_text(encoding="utf-8")
        m = re.search(r'<link rel="canonical" href="([^"]+)"', txt)
        if not m:
            continue
        canon = m.group(1).rstrip("/") + "/"
        rel = page.parent.relative_to(root).as_posix()
        here = BASE if rel == "." else BASE + rel + "/"
        if page.parent == root or canon == here:
            continue
        def fix(mm):
            try:
                data = json.loads(mm.group(2))
            except Exception:
                return mm.group(0)
            graph = data.get("@graph")
            if not isinstance(graph, list):
                return mm.group(0)
            keep = []
            dropped = 0
            for node in graph:
                types = node.get("@type")
                types = types if isinstance(types, list) else [types]
                if "Recipe" in types:
                    dropped += 1
                    continue
                if isinstance(node.get("@id"), str):
                    node["@id"] = node["@id"].replace(here, canon)
                if isinstance(node.get("url"), str):
                    node["url"] = node["url"].replace(here, canon)
                keep.append(node)
            if not dropped:
                return mm.group(0)
            data["@graph"] = keep
            done.append((str(page.relative_to(root)), dropped))
            return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)
        new = LD.sub(fix, txt)
        if new != txt and not dry:
            page.write_text(new, encoding="utf-8")
    print("alias-recipe: %d aliased page(s) cleaned%s" % (len(done), " (dry run)" if dry else ""))
    for name, n in done[:8]:
        print("   %s: dropped %d Recipe node(s)" % (name, n))
    return 0


def _page(canon, recipe=True):
    graph = [{"@type": "WebPage", "@id": "HERE", "url": "HERE"}]
    if recipe:
        graph.append({"@type": "Recipe", "name": "dish"})
    return ('<!doctype html><html><head><link rel="canonical" href="%s">'
            '<script type="application/ld+json">%s</script></head><body></body></html>'
            % (canon, json.dumps({"@graph": graph}, ensure_ascii=False)))


def recipes(path):
    m = LD.search(path.read_text(encoding="utf-8"))
    if not m:
        return 0
    graph = json.loads(m.group(2)).get("@graph", [])
    return sum(1 for n in graph if "Recipe" in (n.get("@type") if isinstance(n.get("@type"), list) else [n.get("@type")]))


def selftest():
    """Plant the defect: a populated docs/ mirror beside the tree.

    The old walk globbed */index.html across the whole root, so the mirror's pages looked like
    aliases and lost their Recipe node; this fails unless the mirror comes through untouched.
    """
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alias-selftest-"))
    try:
        ok = True
        for rel in ("r/alias", "r/real"):
            (tmp / rel).mkdir(parents=True)
        (tmp / "index.html").write_text(_page(BASE, recipe=False), encoding="utf-8")
        (tmp / "r" / "alias" / "index.html").write_text(_page(BASE + "r/real/"), encoding="utf-8")
        (tmp / "r" / "real" / "index.html").write_text(_page(BASE + "r/real/"), encoding="utf-8")
        (tmp / "docs" / "r" / "alias").mkdir(parents=True)
        (tmp / "docs" / "r" / "real").mkdir(parents=True)
        for rel in ("r/alias", "r/real"):
            shutil.copy(tmp / rel / "index.html", tmp / "docs" / rel / "index.html")
        (tmp / "docs" / "index.html").write_text(_page(BASE, recipe=False), encoding="utf-8")
        main(tmp)
        if recipes(tmp / "r" / "alias" / "index.html") != 0:
            print("selftest FAIL: the alias page in the tree kept its Recipe node")
            ok = False
        if recipes(tmp / "docs" / "r" / "alias" / "index.html") != 1:
            print("selftest FAIL: the docs mirror page lost its Recipe node")
            ok = False
        if recipes(tmp / "docs" / "r" / "real" / "index.html") != 1:
            print("selftest FAIL: the docs mirror's canonical page was touched")
            ok = False
        print("selftest:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    sys.exit(main(ROOT, dry="--dry-run" in sys.argv))
