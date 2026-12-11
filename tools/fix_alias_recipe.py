#!/usr/bin/env python3
"""An aliased page must not declare its own Recipe.

/r/hummus/ is a noindex alias canonicalised to /r/hommos-tahina/. Leaving a full Recipe graph on it
means two pages claim the same dish with different numbers. On any page whose canonical points
somewhere else, the Recipe node is removed from the JSON-LD graph (WebPage and BreadcrumbList stay,
with their @id on the canonical URL).

    python3 tools/fix_alias_recipe.py [--dry-run]
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)

def main():
    dry = "--dry-run" in sys.argv
    done = []
    for page in sorted(ROOT.rglob("*/index.html")) + sorted(ROOT.glob("index.html")):
        txt = page.read_text(encoding="utf-8")
        m = re.search(r'<link rel="canonical" href="([^"]+)"', txt)
        if not m:
            continue
        canon = m.group(1).rstrip("/") + "/"
        here = "https://anabosha1998-cloud.github.io/akl-el-naharda/" + str(page.parent.relative_to(ROOT)).strip(".") + "/"
        if page.parent == ROOT or canon == here:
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
            done.append((str(page), dropped))
            return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)
        new = LD.sub(fix, txt)
        if new != txt and not dry:
            page.write_text(new, encoding="utf-8")
    print("alias-recipe: %d aliased page(s) cleaned%s" % (len(done), " (dry run)" if dry else ""))
    for name, n in done[:8]:
        print("   %s: dropped %d Recipe node(s)" % (name, n))
    return 0

sys.exit(main())
