#!/usr/bin/env python3
"""The keywords of a recipe page follow its actual section, not the one it used to be in.

When a dish moves section, its JSON-LD keywords kept the old cuisine («بط بالبرتقال، مصري، مصر»).
This rebuilds the cuisine words from the visible crumb label and the country in the lead line, and
leaves the dish name and the generic tail alone.

    python3 tools/fix_keywords_section.py [--dry-run]
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
CRUMB = re.compile(r'class="crumb"><a href="\.\./\.\./">[^<]*</a>\s*/\s*<a href="\.\./\.\./[a-z0-9\-]+/">([^<]+)</a>')
LEAD = re.compile(r'class="rlead">([^·<]+)·')
TAIL = ["وصفات بيتي", "مقادير", "خطوات"]
REGIONS = {"ليموزان", "صقلية", "نيس"}
SECTION_COUNTRY = {"مصري": "مصر", "حلو مصري": "مصر", "لبناني": "لبنان", "فرنسي": "فرنسا",
                   "إيطالي": "إيطاليا", "عراقي": "العراق", "سعودي": "السعودية", "أكلات تراثية": "",
                   "سناكس": ""}
CUISINES = {"مصري", "مصر", "لبناني", "لبنان", "فرنسي", "فرنسا", "إيطالي", "إيطاليا", "عراقي",
            "العراق", "سعودي", "السعودية", "خليجي", "مغربي", "المغرب", "تركي", "سوري", "سوريا",
            "أكلات تراثية", "تراثي", "سناكس", "حلو مصري", "أكل مصري"}


def main():
    dry = "--dry-run" in sys.argv
    fixed = []
    for page in sorted(ROOT.glob("r/*/index.html")):
        txt = page.read_text(encoding="utf-8")
        c = CRUMB.search(txt)
        if not c:
            continue
        section = c.group(1).strip()
        lead = LEAD.search(txt)
        # the country comes from the section, never from the old lead line
        country = SECTION_COUNTRY.get(section, lead.group(1).strip() if lead else "")
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", txt, re.S)
        if not h1:
            continue
        dish = re.sub(r"<[^>]+>", "", h1.group(1)).strip()

        def fix(mm):
            try:
                data = json.loads(mm.group(2))
            except Exception:
                return mm.group(0)
            graph = data.get("@graph")
            if not isinstance(graph, list):
                return mm.group(0)
            # the cuisine keyword comes from the page's own recipeCuisine, so the two cannot disagree
            cuisine = ""
            for node in graph:
                types = node.get("@type")
                types = types if isinstance(types, list) else [types]
                if "Recipe" in types and isinstance(node.get("recipeCuisine"), str):
                    cuisine = node["recipeCuisine"].strip()
                    break
            changed = False
            for node in graph:
                kw = node.get("keywords")
                if not isinstance(kw, str):
                    continue
                words = [w.strip() for w in kw.split("،") if w.strip()]
                kept = []
                for w in words:
                    if w in CUISINES or w in TAIL or w == dish or w in kept or w in dish:
                        continue
                    kept.append(w)
                head = [dish] + ([section] if section else []) + ([cuisine] if cuisine and cuisine != section else [])
                if country and country not in head:
                    head.append(country)
                region = lead.group(1).strip() if lead else ""
                if region in REGIONS and region not in head:
                    head.append(region)  # a named region (ليموزان، صقلية، نيس), never a lead label
                want = head + TAIL
                for w in kept:
                    if w not in want:
                        want.append(w)
                new = "، ".join(want)
                if new != kw:
                    node["keywords"] = new
                    changed = True
            if not changed:
                return mm.group(0)
            fixed.append((str(page.relative_to(ROOT)), section, country))
            return mm.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + mm.group(3)

        new = LD.sub(fix, txt)
        if new != txt and not dry:
            page.write_text(new, encoding="utf-8")
    print("keywords: %d page(s) re-cuisined%s" % (len(fixed), " (dry run)" if dry else ""))
    for name, section, country in fixed[:10]:
        print("   %s -> %s / %s" % (name, section, country))
    return 0


sys.exit(main())
