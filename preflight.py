#!/usr/bin/env python3
"""Pre-publish check. Run from the repo root:  python3 preflight.py

Fails (exit 1) when any page disagrees with its own path:
  * canonical or og:url pointing at another page (audit/canonical-aliases.json lists the
    deliberately merged duplicates, e.g. r/hummus -> r/hommos-tahina)
  * og:image that is not the page's own share image
  * internal links that end in /index.html instead of a directory URL
  * a missing twitter/og share tag
It compares every page against its actual location on disk, so a page generated into the
wrong directory fails here. `python3 /tmp/gate.py` runs the same checks plus the content ones.
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).parent
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
fails = []
try:
    ALIASES = json.loads((ROOT / "audit" / "canonical-aliases.json").read_text(encoding="utf-8"))
except Exception:
    ALIASES = {}
for page in sorted((ROOT / "r").glob("*/index.html")):
    pid = page.parent.name
    want = BASE + "r/%s/" % (ALIASES[pid]["target"] if pid in ALIASES else pid)
    h = page.read_text(encoding="utf-8")
    can = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    ogu = re.search(r'<meta property="og:url" content="([^"]+)"', h)
    ogi = re.search(r'<meta property="og:image" content="([^"]+)"', h)
    if not can or can.group(1) != want:
        fails.append("%s canonical %s, expected %s" % (pid, can.group(1) if can else "missing", want))
    if not ogu or ogu.group(1) != want:
        fails.append("%s og:url %s, expected %s" % (pid, ogu.group(1) if ogu else "missing", want))
    if ogi and pid not in ALIASES and ("assets/og/%s.jpg" % pid) not in ogi.group(1):
        fails.append("%s og:image %s is not its own share image" % (pid, ogi.group(1)))
for page in sorted(ROOT.rglob("*.html")):
    h = page.read_text(encoding="utf-8")
    for m in re.finditer(r'href="([^"]*index\.html[^"]*)"', h):
        fails.append("%s links to %s" % (page.relative_to(ROOT), m.group(1)))
    for tag in ('name="twitter:card"', 'name="twitter:title"', 'name="twitter:description"',
                'name="twitter:image"', 'property="og:title"', 'property="og:description"',
                'property="og:image"'):
        if tag not in h:
            fails.append("%s has no %s" % (page.relative_to(ROOT), tag))
for f in fails[:40]:
    print("FAIL:", f)
print("preflight: %s (%d failures)" % ("FAIL" if fails else "PASS", len(fails)))
sys.exit(1 if fails else 0)
