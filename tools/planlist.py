#!/usr/bin/env python3
"""The planner's suggestion list comes from data.js, never from a hand-kept list.

The datalist in /planner/ is the only place a dish name can be picked from. It used to be 90
hand-written options against 241 recipes, so most of the catalogue could not be picked and some
options named dishes that do not exist. This rewrites the datalist from the live recipe titles on
every publish.

    python3 tools/planlist.py [--dry-run]
"""
import html, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "planner/index.html"
DATA = ROOT / "assets/data.js"

def titles():
    txt = DATA.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, _ = json.JSONDecoder().raw_decode(txt[start:])
    out = []
    for r in arr:
        t = (r.get("t") or "").strip()
        if t and t not in out:
            out.append(t)
    return out

def main():
    dry = "--dry-run" in sys.argv
    names = titles()
    page = PAGE.read_text(encoding="utf-8")
    opts = "".join('<option value="%s">' % html.escape(n, quote=True) for n in names)
    new, n = re.subn(r'<datalist id="recipeNames">.*?</datalist>',
                     '<datalist id="recipeNames">' + opts + '</datalist>', page, flags=re.S)
    changed = new != page
    if changed and not dry:
        PAGE.write_text(new, encoding="utf-8")
    print("planlist: %d suggestion(s) from data.js%s" % (len(names), "" if changed else " (already current)"))
    return 0

sys.exit(main())
