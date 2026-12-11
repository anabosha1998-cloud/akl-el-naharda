#!/usr/bin/env python3
"""Keep the JSON-LD BreadcrumbList and the visible breadcrumb on the same section.

The visible crumb comes from the page's own section link; the structured breadcrumb was written once
at build time. When a recipe moves section the two drift apart, so this rewrites position 2 of the
BreadcrumbList from the visible crumb on every publish.

    python3 tools/fix_breadcrumb.py [--dry-run]
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
CRUMB = re.compile(r'class="crumb"><a href="\.\./\.\./">[^<]*</a>\s*/\s*<a href="\.\./\.\./([a-z0-9\-]+)/">([^<]+)</a>')


def main():
    dry = "--dry-run" in sys.argv
    fixed = []
    for page in sorted(ROOT.glob("r/*/index.html")):
        txt = page.read_text(encoding="utf-8")
        m = CRUMB.search(txt)
        if not m:
            continue
        slug, name = m.group(1), m.group(2)
        want = "https://anabosha1998-cloud.github.io/akl-el-naharda/%s/" % slug

        def fix(mm):
            try:
                data = json.loads(mm.group(2))
            except Exception:
                return mm.group(0)
            graph = data.get("@graph")
            if not isinstance(graph, list):
                return mm.group(0)
            changed = False
            for node in graph:
                types = node.get("@type")
                types = types if isinstance(types, list) else [types]
                if "BreadcrumbList" not in types:
                    continue
                for item in node.get("itemListElement") or []:
                    if item.get("position") == 2 and (item.get("item") != want or item.get("name") != name):
                        item["item"] = want
                        item["name"] = name
                        changed = True
            if not changed:
                return mm.group(0)
            fixed.append((str(page.relative_to(ROOT)), slug))
            return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)

        new = LD.sub(fix, txt)
        if new != txt and not dry:
            page.write_text(new, encoding="utf-8")
    # section pages: the structured breadcrumb takes the label the visitor sees, not a longer name
    hubs = []
    for page in sorted(ROOT.glob("*/index.html")):
        if page.parent.name in ("r", "assets", "audit"):
            continue
        txt = page.read_text(encoding="utf-8")
        m = re.search(r'class="crumb"[^>]*>(.*?)</p>', txt, re.S)
        if not m:
            continue
        segs = [s.strip() for s in re.sub(r"<[^>]+>", "|", m.group(1)).split("|")]
        segs = [s for s in segs if s and s != "/" and not s.startswith("/")]
        if not segs:
            continue
        name = segs[-1]
        want = "https://anabosha1998-cloud.github.io/akl-el-naharda/%s/" % page.parent.name

        def fixhub(mm, name=name, want=want):
            try:
                data = json.loads(mm.group(2))
            except Exception:
                return mm.group(0)
            graph = data.get("@graph")
            if not isinstance(graph, list):
                return mm.group(0)
            changed = False
            for node in graph:
                types = node.get("@type")
                types = types if isinstance(types, list) else [types]
                if "BreadcrumbList" not in types:
                    continue
                for item in node.get("itemListElement") or []:
                    if item.get("position") == 2 and (item.get("name") != name or item.get("item") != want):
                        item["name"] = name
                        item["item"] = want
                        changed = True
            if not changed:
                return mm.group(0)
            hubs.append((page.parent.name, name))
            return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)

        new = LD.sub(fixhub, txt)
        if new != txt and not dry:
            page.write_text(new, encoding="utf-8")

    print("breadcrumb: %d recipe page(s) and %d section page(s) realigned%s" % (
        len(fixed), len(hubs), " (dry run)" if dry else ""))
    for name, slug in fixed[:8]:
        print("   %s -> /%s/" % (name, slug))
    return 0


sys.exit(main())
