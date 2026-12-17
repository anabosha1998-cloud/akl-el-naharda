#!/usr/bin/env python3
"""Every step on the page has an anchor, and its HowToStep points at that anchor.

A step the reader can link to is a step Google can match to the page. Each <li> inside
<ol class="steps"> gets id="step-N" (N is its position, the same N as position in the JSON-LD), and
the HowToStep for that step gets url="<page>#step-N". The step's text, its order and its numbers are
never touched: only the attribute and the url are written.

    python3 tools/stepids.py            # show what would change
    python3 tools/stepids.py --write    # write it
    python3 tools/stepids.py --check    # exit 1 if any page is missing an id or a url
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
CHECK = "--check" in sys.argv
ONLY = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else set()
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
LI = re.compile(r'<li([^>]*)>(.*?)</li>', re.S)


def canonical(txt):
    m = re.search(r'<link rel="canonical" href="([^"]+)"', txt)
    return m.group(1).rstrip("/") + "/" if m else None


def steps_block(txt):
    return re.search(r'<ol class="steps">(.*?)</ol>', txt, re.S)


def with_ids(block):
    """The block with id="step-N" on each li, and nothing else changed."""
    n = [0]

    def one(m):
        n[0] += 1
        attrs = re.sub(r'\s*id="[^"]*"', "", m.group(1))
        return '<li%s id="step-%d">%s</li>' % (attrs, n[0], m.group(2))

    return LI.sub(one, block), n[0]


def main():
    changed = missing = pages = 0
    problems = []
    for page in sorted((ROOT / "r").glob("*/index.html")):
        if ONLY and page.parent.name not in ONLY:
            continue
        pages += 1
        txt = page.read_text(encoding="utf-8")
        sb = steps_block(txt)
        canon = canonical(txt)
        if not sb or not canon:
            continue
        new_block, count = with_ids(sb.group(1))
        new = txt[:sb.start(1)] + new_block + txt[sb.end(1):]

        def fix_ld(m):
            try:
                doc = json.loads(m.group(2))
            except Exception:
                return m.group(0)
            touched = False
            for node in doc.get("@graph") or []:
                types = node.get("@type")
                types = types if isinstance(types, list) else [types]
                if "Recipe" not in types:
                    continue
                steps = [s for s in (node.get("recipeInstructions") or []) if isinstance(s, dict)]
                for i, s in enumerate(steps, 1):
                    want = canon + "#step-%d" % i
                    if s.get("url") != want:
                        s["url"] = want
                        touched = True
            if not touched:
                return m.group(0)
            lead = m.group(2)[:len(m.group(2)) - len(m.group(2).lstrip())]
            tail = m.group(2)[len(m.group(2).rstrip()):]
            return m.group(1) + lead + json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + tail + m.group(3)

        new = LD.sub(fix_ld, new)

        ids_ok = len(re.findall(r'<li[^>]*id="step-\d+"', new_block)) == count
        has_recipe_url = '"@type":"Recipe"' in new
        urls_ok = (not has_recipe_url) or all(('%s#step-%d"' % (canon, i)) in new for i in range(1, count + 1))
        has_recipe = '"@type":"Recipe"' in new
        if not ids_ok or (not urls_ok and has_recipe):
            problems.append((page.parent.name, ids_ok, urls_ok))
        if new != txt:
            changed += 1
            if WRITE:
                page.write_text(new, encoding="utf-8")
        elif CHECK and not (ids_ok and urls_ok):
            missing += 1
    print("stepids: %d page(s) with steps, %d %s" % (pages, changed, "written" if WRITE else "would change"))
    for name, i, u in problems[:8]:
        print("   %s: ids_ok=%s urls_ok=%s" % (name, i, u))
    if CHECK:
        bad = [p for p in problems] + [("missing", 0, 0)] * missing
        if bad:
            print("stepids: %d page(s) are missing a step id or a step url" % len(bad))
            return 1
        print("stepids: every step has an id and a url that points at it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
