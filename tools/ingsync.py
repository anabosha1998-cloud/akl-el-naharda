#!/usr/bin/env python3
"""وصف المكوّن المنشور هو اللي بيتكتب في JSON-LD، كامل من غير قطع.

الصفوف الظاهرة في الصفحة (`ing-q` + `ing-n` + `ing-sub`) هي المصدر. الـ`recipeIngredient` في
الـJSON-LD بيتولّد منها بنفس الشكل اللي القارئ بيشوفه: «الكمية الاسم (الوصف)». `--check` بيفشل
لو فيه صف ناقص وصفه أو زيادة، و`--write` بيكتب الصفحات.
"""
import json, re, html, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
ROW = re.compile(r'<span class="ing-q"><bdi>(.*?)</bdi></span> <span class="ing-n">(.*?)</span>(?:<em class="ing-sub">(.*?)</em>)?')


def rows(page_html):
    vis = re.sub(r"<script.*?</script>", "", page_html, flags=re.S)
    ul = re.search(r'<ul class="ings">(.*?)</ul>', vis, re.S)
    if not ul:
        return None
    out = []
    for li in re.findall(r"<li[^>]*>(.*?)</li>", ul.group(1), re.S):
        m = ROW.search(li)
        if not m:
            continue
        q, n, sub = (html.unescape(x or "").strip() for x in m.groups())
        if not q or not n:
            continue
        out.append("%s %s%s" % (q, n, " (%s)" % sub if sub else ""))
    return out


def steps_of(page_html):
    vis = re.sub(r"<script.*?</script>", "", page_html, flags=re.S)
    ol = re.search(r'<ol[^>]*steps[^>]*>(.*?)</ol>', vis, re.S)
    if not ol:
        return None
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()
            for x in re.findall(r"<li[^>]*>(.*?)</li>", ol.group(1), re.S)]


def ld_span(page_html):
    m = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', page_html, re.S)
    return (m.start(1), m.end(1), m.group(1)) if m else (None, None, None)


def recipes(obj):
    out = []
    if isinstance(obj, dict):
        if obj.get("@type") == "Recipe":
            out.append(obj)
        for v in obj.values():
            out.extend(recipes(v))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(recipes(v))
    return out


def main():
    try:
        skip = set(json.loads((ROOT / "audit" / "canonical-aliases.json").read_text(encoding="utf-8")))
    except Exception:
        skip = set()
    bad, fixed, total = [], 0, 0
    for page in sorted((ROOT / "r").glob("*/index.html")):
        if page.parent.name in skip:
            continue
        h = page.read_text(encoding="utf-8")
        want = rows(h)
        if not want:
            continue
        total += 1
        s, e, raw = ld_span(h)
        if raw is None:
            bad.append((page.parent.name, "no JSON-LD"))
            continue
        doc = json.loads(raw)
        nodes = recipes(doc)
        if not nodes:
            bad.append((page.parent.name, "no Recipe node"))
            continue
        want_steps = steps_of(h)
        if want_steps:
            got_steps = [x.get("text") for x in (nodes[0].get("recipeInstructions") or []) if isinstance(x, dict)]
            if got_steps != want_steps:
                bad.append((page.parent.name, "JSON-LD steps differ from the page (%d vs %d)" % (len(got_steps), len(want_steps))))
                if WRITE:
                    canon = re.search(r'<link rel="canonical" href="([^"]+)"', h)
                    base = canon.group(1).rstrip("/") + "/" if canon else ""
                    nodes[0]["recipeInstructions"] = [
                        {"@type": "HowToStep", "position": i + 1, "text": x,
                         **({"url": base + "#step-%d" % (i + 1)} if base else {})}
                        for i, x in enumerate(want_steps)]
                    page.write_text(h[:s] + json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + h[e:], encoding="utf-8")
                    fixed += 1
                continue
        got = nodes[0].get("recipeIngredient") or []
        if got == want:
            continue
        short = [i for i, (a, b) in enumerate(zip(got, want)) if a != b]
        bad.append((page.parent.name, "%d of %d rows differ (first: %s)" % (len(short), len(want), got[short[0]] if short else "-")))
        if WRITE:
            nodes[0]["recipeIngredient"] = want
            page.write_text(h[:s] + json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + h[e:], encoding="utf-8")
            fixed += 1
    print("pagesync: %d page(s) checked, %d with a JSON-LD ingredient list different from the published rows" % (total, len(bad)))
    for name, why in bad[:6]:
        print("   - %s :: %s" % (name, why))
    if WRITE:
        print("pagesync: rewrote JSON-LD on %d page(s)" % fixed)
        return 0
    if bad:
        print("pagesync: run python3 tools/ingsync.py --write")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
