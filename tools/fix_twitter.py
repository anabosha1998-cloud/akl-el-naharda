#!/usr/bin/env python3
"""The three Twitter fields are copies of the Open Graph ones, so a stale template cannot survive.

A page built from the duqqa template kept «دقة — ناكل إيه النهاردة» and «10 دقائق» in twitter:title and
twitter:description while og:title and og:description were already correct. This copies og:title,
og:description and og:image into the matching twitter fields on every page and fails loudly if any
page is still out of parity afterwards.

    python3 tools/fix_twitter.py [--dry-run]
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAIRS = [("title", "og:title", "twitter:title"),
         ("description", "og:description", "twitter:description"),
         ("image", "og:image", "twitter:image")]


def get(txt, attr, prop):
    m = re.search(r'<meta %s="%s" content="([^"]*)"' % (attr, re.escape(prop)), txt)
    return m.group(1) if m else None


def main():
    dry = "--dry-run" in sys.argv
    fixed = []
    for page in sorted(ROOT.rglob("*.html")):
        if "/audit/" in str(page):
            continue
        txt = page.read_text(encoding="utf-8")
        new = txt
        changed = []
        for _, og, tw in PAIRS:
            ogv = get(new, "property", og)
            if ogv is None:
                continue
            cur = get(new, "name", tw)
            if cur == ogv:
                continue
            if cur is not None:
                new = re.sub(r'(<meta name="%s" content=")[^"]*(")' % re.escape(tw),
                             lambda m: m.group(1) + ogv + m.group(2), new, count=1)
            else:
                # no twitter field at all: put one right after its Open Graph twin
                new = re.sub(r'(<meta property="%s" content="[^"]*">)' % re.escape(og),
                             lambda m: m.group(1) + '\n<meta name="%s" content="%s">' % (tw, ogv),
                             new, count=1)
            changed.append(tw)
        if new != txt:
            fixed.append((str(page.relative_to(ROOT)), changed))
            if not dry:
                page.write_text(new, encoding="utf-8")
    print("twitter: %d page(s) aligned to their Open Graph values%s" % (len(fixed), " (dry run)" if dry else ""))
    for name, fields in fixed[:8]:
        print("   %s -> %s" % (name, ", ".join(fields)))

    bad = []
    for page in sorted(ROOT.rglob("*.html")):
        if "/audit/" in str(page):
            continue
        txt = page.read_text(encoding="utf-8")
        for _, og, tw in PAIRS:
            ogv = get(txt, "property", og)
            if ogv is not None and get(txt, "name", tw) != ogv:
                bad.append((str(page.relative_to(ROOT)), tw))
    if bad:
        print("PARITY FAILED on %d field(s):" % len(bad))
        for name, tw in bad[:10]:
            print("   %s %s" % (name, tw))
        return 1
    print("parity: every page's twitter title, description and image match their Open Graph values")
    return 0


sys.exit(main())
