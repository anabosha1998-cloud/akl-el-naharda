#!/usr/bin/env python3
"""One cache key per asset, across every page, computed once from the asset's own bytes.

Each versioned asset gets ?v=<first 8 of its md5>, and every page is rewritten to that key, so a
page can never pin an old copy of a script while the rest of the site has a new one. Run by
tools/publish.py before the gate; safe to run any time (it is idempotent).
"""
import hashlib, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ["assets/style.css", "assets/app.js", "assets/data.js", "assets/menu.js"]

keys = {}
for rel in ASSETS:
    p = ROOT / rel
    if not p.exists():
        continue
    keys[rel] = hashlib.md5(p.read_bytes()).hexdigest()[:8]

changed = 0
for page in sorted(ROOT.rglob("*.html")):
    txt = page.read_text(encoding="utf-8")
    new = txt
    for rel, key in keys.items():
        name = rel.split("/", 1)[1]
        new = re.sub(r"(assets/" + re.escape(name) + r")\?v=[0-9a-f]*", r"\1?v=" + key, new)
        new = re.sub(r'(src="[^"]*assets/' + re.escape(name) + r')(\")', r"\1?v=" + key + r"\2", new)
        new = re.sub(r'(href="[^"]*assets/' + re.escape(name) + r')(\")', r"\1?v=" + key + r"\2", new)
    if new != txt:
        page.write_text(new, encoding="utf-8")
        changed += 1

print("stamp: " + " · ".join("%s=%s" % (k.split("/")[-1], v) for k, v in keys.items()) + " · %d page(s) rewritten" % changed)
sys.exit(0)
