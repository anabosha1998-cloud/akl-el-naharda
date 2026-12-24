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
    "saudi-helw": ("حلو سعودي", "السعودية"),
    "turath": ("أكلات تراثية", ""),
    "snacks": ("سناكس", ""),
}
# A region is more precise than its country and is not drift: these pages keep their own label.
DIFFS = {"سهل", "متوسط", "صعب"}
REGION = {"clafoutis": "ليموزان", "pasta-norma": "صقلية", "salade-nicoise": "نيس"}
EGYPT_LEADS = {"مصر", "مصري", "الصعيد", "الصعيد وأسوان", "النوبة", "أسوان"}
# country words that may sit in a lead line; a section with no country keeps none of them
COUNTRIES = EGYPT_LEADS | {"لبنان", "لبناني", "فرنسا", "فرنسي", "إيطاليا", "إيطالي", "العراق", "عراقي",
                         "السعودية", "سعودي", "سوريا", "سوري", "تركيا", "تركي", "المغرب", "مغربي",
                         "خليجي", "حلو مصري", "أكل مصري"}
# A category section (سناكس، أكلات تراثية) names no country, but recipeCuisine must still be a real
# cuisine, so each dish in those sections carries its own. Anything missing here is left alone and
# reported, never guessed.
CATEGORY_CUISINE = {
    # أكلات تراثية
    "fatta-lahma": "مصري", "feteer-meshaltet": "مصري", "reqaq-lahma": "مصري",
    "maqluba": "شامي", "couscous": "مغربي", "harees": "خليجي",
    "makbous-omani": "عماني", "shuwa-omani": "عماني", "mansaf": "أردني", "musakhan": "فلسطيني",
    "mataziz": "سعودي", "zurbian": "سعودي", "raqsh": "سعودي", "maghash": "سعودي",
    # سناكس
    "batates-tawabel": "مصري", "batates-maqlia-mtabla": "مصري", "fishar-karamel": "مصري",
    "fishar-shokolata": "مصري", "fishar-shokolata-bayda": "مصري", "makarona-maqlia": "مصري",
    "hommos-mohammas": "مصري", "shibsi-bayti": "مصري", "korat-batates-jebna": "مصري",
    "qushur-batates": "مصري", "fishar-zebda-malh": "مصري", "fishar-jebna": "مصري",
    "fishar-shata-lemon": "مصري", "fishar-asal-qirfa": "مصري", "kettle-corn": "أمريكي",
    "sheeriya-moqarmasha": "مصري", "tortilla-chips": "مكسيكي", "foul-moqarmash": "مصري",
    "tirmis-mmallah": "مصري", "asabe3-mozzarella": "إيطالي", "nagets-dajaj": "أمريكي",
    "popcorn-chicken": "أمريكي", "batates-bil-jebna": "مصري", "korat-shokolata": "مصري",
    "cake-kob": "أمريكي", "cookies-shofan": "أمريكي", "sodani-asal": "مصري",
}
CUISINES = {"مصري", "مصر", "لبناني", "لبنان", "فرنسي", "فرنسا", "إيطالي", "إيطاليا", "عراقي",
            "العراق", "سعودي", "السعودية", "خليجي", "مغربي", "المغرب", "تركي", "سوري", "سوريا",
            "أكلات تراثية", "تراثي", "سناكس", "حلو مصري", "أكل مصري",
            "شامي", "مكسيكي", "أمريكي", "عماني", "أردني", "فلسطيني",
            "ليموزان", "صقلية", "نيس"}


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
        cuisine = label if country else CATEGORY_CUISINE.get(rid)
        if not cuisine:
            print("   ! %s (%s) has no cuisine in CATEGORY_CUISINE - left alone" % (rid, slug))
            continue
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
            # a category section shows its own label (سناكس، أكلات تراثية); a country section its country;
            # a dish with a named region shows the region, which is more precise than the country.
            region = REGION.get(rid)
            if region:
                ok = {region}
                want = region
            elif country:
                ok = {country, label}
                want = country
            else:
                ok = {label}
                want = label
            if cur in ok:
                return m.group(0)
            if cur in DIFFS:
                # the line starts with the difficulty: put the label in front, keep the difficulty
                return m.group(1) + want + " · " + cur + " " + m.group(3)
            return m.group(1) + want + " " + m.group(3)
        new = LEAD.sub(lead, new, count=1)
        # spacing around the separator, so a rewritten lead reads like the rest of the site
        def tidy(m):
            body = re.sub(r'\s*·\s*', ' · ', m.group(2)).strip()
            body = re.sub(r'^(·\s*)+', '', body)
            return m.group(1) + body
        new = re.sub(r'(class="rlead">)([^<]*)', tidy, new, count=1)

        def addiff(m):
            parts = [q.strip() for q in m.group(2).split("·")]
            if len(parts) == 2 and rec.get("diff"):
                parts.insert(1, rec["diff"])  # difficulty comes from data.js like everything else
            return m.group(1) + " · ".join(parts)
        new = re.sub(r'(class="rlead">)([^<]*)', addiff, new, count=1)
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
                if "Recipe" in types and cur_cu != cuisine:
                    node["recipeCuisine"] = cuisine
                    changed = True
                kw = node.get("keywords")
                if isinstance(kw, str):
                    words = [w.strip() for w in kw.split("،") if w.strip()]
                    kept = []
                    for w in words:
                        if w in CUISINES or w in TAIL or w == dish or w in kept or w in dish:
                            continue
                        kept.append(w)
                    head = [dish, label] + ([country] if country else [cuisine])
                    region = REGION.get(rid)
                    if region and region not in head:
                        head.append(region)
                    want = head + TAIL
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
