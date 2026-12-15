#!/usr/bin/env python3
"""يصلّح recipeCuisine في الداتا المنظمة من audit/recipe-cuisine.json (مطبخ الطبق، مش اسم القسم).

    python3 tools/fix_cuisine.py [--write]
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAP = ROOT / "audit" / "recipe-cuisine.json"
WRITE = "--write" in sys.argv


def main():
    data = json.loads(MAP.read_text(encoding="utf-8"))["entries"]
    changed = 0
    for rid, cuisine in sorted(data.items()):
        for base in (ROOT / "r", ROOT / "docs" / "r"):
            p = base / rid / "index.html"
            if not p.exists():
                continue
            t = p.read_text(encoding="utf-8")
            new = re.sub(r'"recipeCuisine":"[^"]*"', '"recipeCuisine":"%s"' % cuisine, t)
            if new != t:
                changed += 1
                print("%s -> %s (%s)" % (rid, cuisine, p.relative_to(ROOT)))
                if WRITE:
                    p.write_text(new, encoding="utf-8")
    print("fix_cuisine: %d page(s) %s" % (changed, "written" if WRITE else "would change"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
