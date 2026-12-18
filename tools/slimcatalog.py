#!/usr/bin/env python3
"""Build the runtime catalogue every page loads, assets/catalog.js, from assets/data.js.

data.js stays the build source: gen.py and syncdata.py write it and every gate check reads it.
The page HTML already carries every step and tip, and no client script reads them from RECIPES
(app.js and enkaz.js read id, t, c, cname, slug, color, e, time, serves, diff, tags, ingTags, ings),
so the copy the browser downloads drops steps and tip: 1,003,227 bytes becomes about 379,000.

    python3 tools/slimcatalog.py           # write assets/catalog.js from assets/data.js
    python3 tools/slimcatalog.py --check   # fail if catalog.js is not what data.js builds
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "data.js"
OUT = ROOT / "assets" / "catalog.js"
DROP = ("steps", "tip")


def build():
    txt = SRC.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, end = json.JSONDecoder().raw_decode(txt[start:])
    slim = [{k: v for k, v in r.items() if k not in DROP} for r in arr]
    head = txt[: txt.index("window.RECIPES")]
    return head + "window.RECIPES = " + json.dumps(slim, ensure_ascii=False, separators=(",", ":")) + txt[start + end:]


def main():
    out = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != out:
            print("catalog: assets/catalog.js is not what data.js builds - run python3 tools/slimcatalog.py")
            return 1
        print("catalog: assets/catalog.js matches data.js")
        return 0
    OUT.write_text(out, encoding="utf-8")
    print("catalog: wrote assets/catalog.js (%d bytes)" % len(out.encode()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
