#!/usr/bin/env python3
"""One canonical tag per ingredient, and every tag a recipe uses selectable in the picker.

Two problems this fixes. Recipes spelled the same ingredient several ways (olive_oil, oliveoil,
olive oil, olive-oil), so a picked ingredient matched only some recipes. And 105 ingredient tags used
by recipes were missing from the picker, so a missing-ingredient label fell back to raw English and
107 recipes could never reach a full match.

    python3 tools/normalize_tags.py [--dry-run]

Idempotent: running it again changes nothing.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "assets/data.js"

# one canonical tag per ingredient: only spellings of the same thing
ALIAS = {
    "egg": "eggs", "بيض": "eggs",
    "فراخ": "chicken",
    "جوز هند": "coconut",
    "دقيق": "flour",
    "زبدة": "butter",
    "سمن": "ghee",
    "سميد": "semolina",
    "مرق": "stock", "broth": "stock",
    "مكسرات": "nuts",
    "قشطة": "cream",
    "عجوة": "dates",
    "سمسم": "sesame",
    "سمك موسى": "fish",
    "aubergine": "eggplant",
    "cracked wheat": "burghul", "bulgur": "burghul",
    "minced meat": "minced",
    "green_pepper": "pepper", "greenpepper": "pepper",
    "olive_oil": "olive-oil", "oliveoil": "olive-oil", "olive oil": "olive-oil",
    "pinenuts": "pine-nuts",
    "baking powder": "bakingpowder",
    "beans": "whitebeans",
    "fava beans": "fava",
    "tomato paste": "paste",
    "beetroot": "beet",
    "lobia": "greenbeans",
    "starch": "cornstarch", "cornflour": "cornstarch",
    "bay": "bayleaf",
    "spices": "spice",
    "جمبري": "shrimp",
    "شربات": "syrup", "قطر": "syrup",
    "كنافة": "konafa",
    "بقسماط": "breadcrumbs",
    "جلوكوز": "glucose",
    "فول سوداني": "peanuts",
    "شعرية": "vermicelli",
}

# ingredients that were used by recipes but were not selectable at all
NEW = {
    "popcorn": "فشار",
    "breadcrumbs": "بقسماط",
    "powdered sugar": "سكر بودرة",
    "olive-oil": "زيت زيتون",
    "lamb": "لحمة ضاني",
    "pistachio": "فستق",
    "chocolate": "شوكولاتة",
    "mastic": "مستكة",
    "honey": "عسل",
    "shrimp": "جمبري",
    "orange": "برتقال",
    "condensed milk": "لبن مكثف",
    "oats": "شوفان",
    "rose water": "مية ورد",
    "duck": "بط",
    "tuna": "تونة",
    "cherries": "كرز",
    "tortilla": "تورتيلا",
    "lupin beans": "ترمس",
    "biscuits": "بسكوت",
    "cocoa": "كاكاو",
    "banana": "موز",
    "peanuts": "فول سوداني",
    "malban": "ملبن",
    "konafa": "كنافة",
    "glucose": "جلوكوز",
    "vineleaves": "ورق عنب",
    "pigeon": "حمام",
    "ginger": "زنجبيل",
    "sausage": "سجق",
    "basturma": "بسطرمة",
    "bran": "ردة",
    "mahlab": "محلب",
    "saffron": "زعفران",
    "pomegranate": "رمان",
    "clove": "قرنفل",
    "taro": "قلقاس",
    "chard": "سلق",
    "herring": "رنجة",
    "cornmeal": "دقيق ذرة",
    "steak": "ستيك",
    "gizzard": "قوانص",
    "rosemary": "روزماري",
    "bechamel": "بشاميل",
    "cheddar": "شيدر",
    "fat": "دهن",
    "crab": "كابوريا",
    "whitepepper": "فلفل أبيض",
    "artichoke": "خرشوف",
    "orzo": "لسان عصفور",
    "curry": "كاري",
    "quail": "سمان",
    "soy": "صوص صويا",
    "marjoram": "بردقوش",
    "calamari": "كاليماري",
    "trotters": "كوارع",
    "allspice": "سبع بهارات",
    "vermicelli": "شعرية",
    "syrup": "شربات",
    "حمص محمص": "حمص محمص",
    "لبن بودرة": "لبن بودرة",
    "خضار": "خضار",
    "walnut": "عين جمل",
    "mayonnaise": "مايونيز",
    "jam": "مربى",
    "turkey": "ديك رومي",
    "riceflour": "طحين أرز",
}


def main():
    dry = "--dry-run" in sys.argv
    txt = DATA.read_text(encoding="utf-8")
    pi = txt.index("window.PANTRY")
    pstart = txt.index("[", pi)
    pantry, pend = json.JSONDecoder().raw_decode(txt[pstart:])
    rend = pstart + pend
    ri = txt.index("window.RECIPES")
    rstart = txt.index("[", ri)
    recipes, rlen = json.JSONDecoder().raw_decode(txt[rstart:])
    rend2 = rstart + rlen

    merged = 0
    for r in recipes:
        tags = []
        for t in r.get("ingTags") or []:
            c = ALIAS.get(t, t)
            if c != t:
                merged += 1
            if c not in tags:
                tags.append(c)
        r["ingTags"] = tags

    have = set()
    for p in pantry:
        p["tags"] = [ALIAS.get(t, t) for t in p["tags"]]
        have.update(p["tags"])

    added = []
    for r in recipes:
        for t in r.get("ingTags") or []:
            if t in have:
                continue
            label = NEW.get(t)
            if not label:
                print("   ! no label for tag %r (used by %s)" % (t, r["id"]))
                continue
            pantry.append({"t": label, "tags": [t]})
            have.add(t)
            added.append((t, label))

    # keep one picker entry per tag set: drop a tag that another entry already offers
    seen, dedup = set(), []
    for p in pantry:
        p["tags"] = [t for t in p["tags"] if t not in seen]
        if not p["tags"]:
            continue
        seen.update(p["tags"])
        dedup.append(p)
    pantry = dedup

    new_txt = (txt[:rstart] + json.dumps(recipes, ensure_ascii=False, separators=(",", ":"))
               + txt[rstart + rlen:pstart] + json.dumps(pantry, ensure_ascii=False, separators=(",", ":"))
               + txt[pstart + pend:])
    if not dry:
        DATA.write_text(new_txt, encoding="utf-8")
    print("tags: %d spelling(s) merged, %d new picker entr(ies), %d picker tag(s) total%s"
          % (merged, len(added), len(have), " (dry run)" if dry else ""))
    for t, l in added:
        print("   + %s = %s" % (t, l))
    return 0


sys.exit(main())
