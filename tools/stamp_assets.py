#!/usr/bin/env python3
"""One cache key per local asset, across every page, computed from the asset's own bytes.

Every file in assets/ that ends in .js or .css gets ?v=<first 8 of its md5>, and every page that
loads it is rewritten to that key - whether the reference already carried a token or not. That is
what stops a page from pinning an old copy of a script: data.js, app.js, enkaz.js, menu.js,
count.js, plan-allocate.js, style.css, and anything added later.

    python3 tools/stamp_assets.py
"""
import hashlib, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSET_DIR = ROOT / "assets"

keys = {}
for f in sorted(ASSET_DIR.iterdir()):
    if f.is_file() and f.suffix in (".js", ".css"):
        keys[f.name] = hashlib.md5(f.read_bytes()).hexdigest()[:8]

changed = 0
for page in sorted(ROOT.rglob("*.html")):
    txt = page.read_text(encoding="utf-8")
    new = txt
    for name, key in keys.items():
        pat = re.compile(r'((?:src|href)="[^"]*?assets/' + re.escape(name) + r')(\?v=[0-9a-z]*)?(")')
        new = pat.sub(lambda m, k=key: m.group(1) + "?v=" + k + m.group(3), new)
    if new != txt:
        page.write_text(new, encoding="utf-8")
        changed += 1

print("stamp: " + " · ".join("%s=%s" % (n, k) for n, k in sorted(keys.items())) +
      " · %d page(s) rewritten" % changed)
sys.exit(0)
