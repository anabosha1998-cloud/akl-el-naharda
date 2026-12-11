#!/usr/bin/env python3
"""One source for a recipe's section: data.js.

The visible breadcrumb, the country in the lead line, the JSON-LD recipeCuisine and the keywords all
come from the recipe's section slug in data.js, so a page cannot say one thing in its breadcrumb and
another in its structured data.

    python3 tools/fix_section.py [--dry-run]
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "assets/data.js"
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
CRUMB = re.compile(r'(<p class="crumb">.*?</p>)', re.S)
CRUMB_LINK = re.compile(r'(<a href="\.\./\.\./)([a-z0-9\-]+)(/">)([^<]+)(</a>)')
LEAD = re.compile(r'(class="rlead">)([^·<]+)(·)')
TAIL = ["وصفات بيتي", "مقادير", "خطوات"]
SECTIONS = {
    "masry": ("مصري", "مصر"),
    "helw": ("حلو مصري", "مصر"),
    "lubnani": ("لبناني", "لبنان"),
    "faransi": ("فرنسي", "فرنسا"),
    "italy": ("إيطالي", "إيطاليا"),
    "iraqi": ("عراقي", "العراق"),
    "saudi": ("سعودي", "السعودية"),
    "turath": ("أكلات تراثية", ""),
    "snacks": ("سناكس", ""),
}
EGYPT_LEADS = {"مصر", "مصري", "الصعيد", "الصعيد وأسوان", "النوبة", "أسوان"}
# country words that may sit in a lead line; a section with no country keeps none of them
COUNTRIES = EGYPT_LEADS | {"لبنان", "لبناني", "فرنسا", "فرنسي", "إيطاليا", "إيطالي", "العراق", "عراقي",
                         "السعودية", "سعودي", "سوريا", "سوري", "تركيا", "تركي", "المغرب", "مغربي",
                         "خليجي", "حلو مصري", "أكل مصري"}
CUISINES = {"مصري", "مصر", "لبناني", "لبنان", "فرنسي", "فرنسا", "إيطالي", "إيطاليا", "عراقي",
            "العراق", "سعودي", "السعودية", "خليجي", "مغربي", "المغرب", "تركي", "سوري", "سوريا",
            "أكلات تراثية", "تراثي", "سناكس", "حلو مصري", "أكل مصري"}


def recipes():
    txt = DATA.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, _ = json.JSONDecoder().raw_decode(txt[start:])
    return {r["id"]: r for r in arr}


def main():
    dry = "--dry-run" in sys.argv
    by_id = recipes()
    changes = []
    for page in sorted(ROOT.glob("r/*/index.html")):
        rid = page.parent.name
        rec = by_id.get(rid)
        if not rec:
            continue
        slug = rec.get("slug") or ""
        if slug not in SECTIONS:
            continue
        label, country = SECTIONS[slug]
        txt = page.read_text(encoding="utf-8")
        new = txt
        def crumb(m):
            return CRUMB_LINK.sub(lambda k: k.group(1) + slug + k.group(3) + label + k.group(5), m.group(1), count=1)
        new = CRUMB.sub(crumb, new, count=1)

        def lead(m):
            cur = m.group(2).strip()
            if slug in ("masry", "helw"):
                # an Egyptian page keeps whatever Egyptian label it carries: مصر، حلو مصري، صعيدي، النوبة
                return m.group(0)
            if not country:
                # a section that names no country (سناكس، أكلات تراثية) makes no country claim in its lead
                return m.group(0) if cur not in COUNTRIES else m.group(1) + m.group(3).lstrip()
            return m.group(0) if cur in (country, label) else m.group(1) + country + " " + m.group(3)
        new = LEAD.sub(lead, new, count=1)
        # spacing around the separator, so a rewritten lead reads like the rest of the site
        def tidy(m):
            body = re.sub(r'\s*·\s*', ' · ', m.group(2)).strip()
            body = re.sub(r'^(·\s*)+', '', body)
            return m.group(1) + body
        new = re.sub(r'(class="rlead">)([^<]*)', tidy, new, count=1)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", new, re.S)
        dish = re.sub(r"<[^>]+>", "", h1.group(1)).strip() if h1 else rec.get("t", "")

        def fixld(mm):
            try:
                data = json.loads(mm.group(2))
            except Exception:
                return mm.group(0)
            graph = data.get("@graph")
            if not isinstance(graph, list):
                return mm.group(0)
            changed = False
            for node in graph:
                types = node.get("@type")
                types = types if isinstance(types, list) else [types]
                cur_cu = node.get("recipeCuisine")
                stray = cur_cu in COUNTRIES or cur_cu in CUISINES
                if "Recipe" in types and cur_cu != label and (country or stray):
                    node["recipeCuisine"] = label
                    changed = True
                kw = node.get("keywords")
                if isinstance(kw, str):
                    words = [w.strip() for w in kw.split("،") if w.strip()]
                    kept = []
                    for w in words:
                        if w in CUISINES or w in TAIL or w == dish or w in kept or w in dish:
                            continue
                        kept.append(w)
                    want = [dish, label] + ([country] if country else []) + TAIL
                    for w in kept:
                        if w not in want:
                            want.append(w)
                    newkw = "، ".join(want)
                    if newkw != kw:
                        node["keywords"] = newkw
                        changed = True
            if not changed:
                return mm.group(0)
            return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)

        new = LD.sub(fixld, new)
        if new != txt:
            changes.append((rid, slug, label, country))
            if not dry:
                page.write_text(new, encoding="utf-8")
    print("section: %d page(s) brought into line%s" % (len(changes), " (dry run)" if dry else ""))
    for rid, slug, label, country in changes[:10]:
        print("   %s -> %s (%s / %s)" % (rid, slug, label, country))
    return 0


sys.exit(main())
