#!/usr/bin/env python3
"""نصيحة المطبخ: مصدر واحد، والنسختين بيتولّدوا منه.

النص الظاهر في الصفحة (`<section class="tip" id="recipe-tip">`) هو المصدر. النص اللي جوجل بيقراه
(`Recipe.subjectOf.text` في JSON-LD) بيتكتب منه، مش بيتكتب بإيد. `--check` بيفشل لو الاتنين
اختلفوا، و`--write` بيصلّح الـJSON-LD من النص الظاهر.
"""
import json, re, html, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
CHECK = "--check" in sys.argv or not WRITE
TIP_NAME = "نصيحة المطبخ"


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def visible_tip(page_html):
    m = re.search(r'<section class="tip"([^>]*)>(.*?)</section>', page_html, re.S)
    if not m:
        return None
    p = re.search(r"<p>(.*?)</p>", m.group(2), re.S)
    return plain(p.group(1)) if p else None


def tip_section_has_id(page_html):
    m = re.search(r'<section class="tip"([^>]*)>', page_html)
    return bool(m) and 'id="recipe-tip"' in m.group(1)


def ldjson_span(page_html):
    m = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', page_html, re.S)
    return (m.start(1), m.end(1), m.group(1)) if m else (None, None, None)


def recipe_nodes(obj):
    out = []
    if isinstance(obj, dict):
        if obj.get("@type") == "Recipe":
            out.append(obj)
        for v in obj.values():
            out.extend(recipe_nodes(v))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(recipe_nodes(v))
    return out


def merged_duplicates():
    """صفحات اتدمجت في غيرها (canonical بيشاور على صفحة تانية) ومش وصفات حيّة، فمالهاش Recipe node."""
    try:
        d = json.loads((ROOT / "audit" / "canonical-aliases.json").read_text(encoding="utf-8"))
    except Exception:
        return set()
    return {k for k in d if isinstance(d[k], dict)}


def main():
    skip = merged_duplicates()
    pages = sorted((ROOT / "r").glob("*/index.html"))
    bad, fixed = [], 0
    for page in pages:
        if page.parent.name in skip:
            continue
        h = page.read_text(encoding="utf-8")
        tip = visible_tip(h)
        if tip is None:
            s0, e0, raw0 = ldjson_span(h)
            if raw0:
                try:
                    n0 = recipe_nodes(json.loads(raw0))
                except Exception:
                    n0 = []
                if n0:
                    sub0 = n0[0].get("subjectOf")
                    if isinstance(sub0, list):
                        sub0 = sub0[0] if sub0 else None
                    if isinstance(sub0, dict) and plain(sub0.get("text") or ""):
                        bad.append((page.parent.name, "JSON-LD carries a tip the reader cannot see"))
            continue
        if not tip_section_has_id(h):
            bad.append((page.parent.name, "tip section without id=recipe-tip"))
            if not WRITE:
                continue
        s, e, raw = ldjson_span(h)
        if raw is None:
            bad.append((page.parent.name, "no JSON-LD"))
            continue
        try:
            doc = json.loads(raw)
        except Exception as ex:
            bad.append((page.parent.name, "JSON-LD does not parse: %s" % ex))
            continue
        nodes = recipe_nodes(doc)
        if not nodes:
            bad.append((page.parent.name, "no Recipe node"))
            continue
        r = nodes[0]
        sub = r.get("subjectOf")
        if isinstance(sub, list):
            sub = sub[0] if sub else None
        cur = (sub or {}).get("text") if isinstance(sub, dict) else None
        if cur is not None and plain(cur) == tip:
            continue
        bad.append((page.parent.name, cur))
        if WRITE:
            if not isinstance(sub, dict):
                sub = {"@type": "CreativeWork", "name": TIP_NAME}
                r["subjectOf"] = sub
            sub["@type"] = sub.get("@type") or "CreativeWork"
            sub["name"] = TIP_NAME
            sub["text"] = tip
            new = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
            page.write_text(h[:s] + new + h[e:], encoding="utf-8")
            fixed += 1
    print("tip: %d page(s) checked, %d with a JSON-LD tip different from the visible one" % (len(pages), len(bad)))
    for name, cur in bad[:8]:
        print("   - %s :: %s" % (name, (cur or "missing")[:90]))
    if WRITE:
        print("tip: wrote the visible tip into JSON-LD on %d page(s)" % fixed)
        return 0
    if bad:
        print("tip: run python3 tools/tipsync.py --write")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
