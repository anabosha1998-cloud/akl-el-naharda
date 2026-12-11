#!/usr/bin/env python3
"""Dedupe the JSON-LD keywords list on every page, keeping the first occurrence of each term.

The recipe template built the list as title + cuisine + cuisine + a few fixed words, so pages came
out reading «سلطة بنجر بالطحينة، مصري، مصري، وصفات بيتي، مقادير، خطوات». This rewrites the list in
place, preserving order, and is safe to run repeatedly.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
changed = 0
for page in sorted(ROOT.rglob("*.html")):
    txt = page.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', txt, re.S)
    if not m:
        continue
    try:
        data = json.loads(m.group(1))
    except Exception:
        continue
    touched = False
    for node in data.get("@graph", []):
        kw = node.get("keywords")
        if isinstance(kw, str):
            parts = [x.strip() for x in kw.split("،") if x.strip()]
            seen, out = set(), []
            for p in parts:
                if p not in seen:
                    seen.add(p)
                    out.append(p)
            if out != parts:
                node["keywords"] = "، ".join(out)
                touched = True
        elif isinstance(kw, list):
            seen, out = set(), []
            for p in kw:
                if p not in seen:
                    seen.add(p)
                    out.append(p)
            if out != kw:
                node["keywords"] = out
                touched = True
    if touched:
        new = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        page.write_text(txt[:m.start(1)] + new + txt[m.end(1):], encoding="utf-8")
        changed += 1
print("keywords: %d page(s) deduped" % changed)
sys.exit(0)
