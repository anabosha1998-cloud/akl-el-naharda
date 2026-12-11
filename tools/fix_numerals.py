#!/usr/bin/env python3
"""Print every Arabic-Indic digit as an ASCII one.

The site writes counts in ASCII everywhere (chips, meta, JSON-LD). A handful of older pages
still print ٤ / ٦ in the visible chip, so the page and its own search snippet disagree. This
normalises the visible digits to match the rest of the site.

    python3 tools/fix_numerals.py [--dry-run]
"""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
AR = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
TABLE = {ord(a): str(i) for i, a in enumerate(AR)}

def main():
    dry = "--dry-run" in sys.argv
    hits = []
    for page in sorted(ROOT.rglob("*.html")):
        txt = page.read_text(encoding="utf-8")
        new = txt.translate(TABLE)
        if new != txt:
            hits.append((str(page.relative_to(ROOT)), sum(1 for c in txt if c in AR)))
            if not dry:
                page.write_text(new, encoding="utf-8")
    print("numerals: %d page(s) rewritten to ASCII digits%s" % (len(hits), " (dry run)" if dry else ""))
    for name, n in hits[:8]:
        print("   %s: %d digit(s)" % (name, n))
    return 0

sys.exit(main())
