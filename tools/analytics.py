#!/usr/bin/env python3
"""One visitor counter tag in every page head, and never a second one.

The counter is GoatCounter: it sets no cookies, stores no personal data, and the script it needs
(assets/count.js) is served from this site's own assets, so a page makes no third-party request
until the beacon after load, and nothing on the page waits for it (the tag is async).

Every page carries the same tag, with the asset's own cache key (?v=) and the right relative
path for the page's depth, so a page can never pin an old copy. Pages are tagged here, at publish
time, instead of by hand: any page that is missing the tag gets it, and a stale key is rewritten.

Run by tools/publish.py before the mirror is copied; safe to run any time (it is idempotent).
"""
import hashlib, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://akl-el-naharda.goatcounter.com/count"
ASSET = "assets/count.js"
TAG = re.compile(r'<script data-goatcounter="[^"]*"[^>]*></script>\n?')

key = hashlib.md5((ROOT / ASSET).read_bytes()).hexdigest()[:8]


# the 404 page is served for a missing path at any depth, so a relative asset path under it
# resolves inside the missing path and 404s. That one page gets an absolute path from the site root.
SITE_ROOT = "/akl-el-naharda"


def snippet(page):
    if page.name == "404.html":
        return '<script data-goatcounter="%s" async src="%s/%s?v=%s"></script>\n' % (SITE, SITE_ROOT, ASSET, key)
    rel = page.parent.relative_to(ROOT).as_posix()
    prefix = "./" if rel == "." else "../" * len(rel.split("/"))
    return '<script data-goatcounter="%s" async src="%s%s?v=%s"></script>\n' % (SITE, prefix, ASSET, key)


added = fixed = 0
for page in sorted(ROOT.rglob("*.html")):
    if "docs" in page.relative_to(ROOT).parts:  # the mirror is copied from the tree, never edited
        continue
    txt = page.read_text(encoding="utf-8")
    new = TAG.sub("", txt)
    if "</head>" not in new:
        sys.exit("analytics: %s has no </head>" % page.relative_to(ROOT).as_posix())
    new = new.replace("</head>", snippet(page) + "</head>", 1)
    if new == txt:
        continue
    if TAG.search(txt):
        fixed += 1
    else:
        added += 1
    page.write_text(new, encoding="utf-8")

print("analytics: count.js?v=%s · %d page(s) tagged, %d refreshed" % (key, added, fixed))
sys.exit(0)
