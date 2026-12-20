#!/usr/bin/env python3
"""Arabic count agreement: 3-10 takes the plural noun, 11+ the singular.

The rule the site already follows for its headline counters (8 مكوّنات أساسية، 17 وصفة فرنسية).
This applies it to every count in the markup: the chips, the meta descriptions, the JSON-LD
descriptions and the body text.

    3-10  ->  وصفات / مكوّنات / دقائق / أفراد
    11+   ->  وصفة / مكوّن / دقيقة / فرد

Numbers 1 and 2 are left alone on purpose: they need a dual or "فرد واحد" phrasing that a
mechanical rewrite cannot choose safely, so they are reported instead of rewritten.

The one exception is the serving count: for exactly two the dual «فردين» already says two, so the
numeral in front of it is wrong. Prose and descriptions read «فردين» with no numeral. The serves
chip keeps its «2 فردين» counter (CHIP below); every other surface, the ingredients heading included,
reads «فردين».

    python3 tools/fix_plurals.py [--dry-run]
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLURAL = {"وصفة": "وصفات", "مكوّن": "مكوّنات", "مكون": "مكونات", "دقيقة": "دقائق", "فرد": "أفراد"}
SINGULAR = {"وصفات": "وصفة", "مكوّنات": "مكوّن", "مكونات": "مكون", "دقائق": "دقيقة", "أفراد": "فرد",
            "وصفتين": "وصفة", "مكوّنين": "مكوّن", "دقيقتين": "دقيقة", "فردين": "فرد"}
FORMS = list(PLURAL) + list(SINGULAR)
PAT = re.compile(r"(?<![\d\u0660-\u0669\-\u2013])(\d+)(\s*)(" + "|".join(sorted(FORMS, key=len, reverse=True)) + r")(?![\u0621-\u064A])")
CHIP = re.compile(r"(<b><bdi>)([\d\u0660-\u0669]+)(</bdi></b><span>)(" + "|".join(sorted(FORMS, key=len, reverse=True)) + r")(</span>)")
AR = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"


def ar2int(s):
    return int("".join(str(AR.index(c)) if c in AR else c for c in s))

DUAL = {"وصفة": "وصفتين", "مكوّن": "مكوّنين", "مكون": "مكونين", "دقيقة": "دقيقتين", "فرد": "فردين"}


def wanted(n, word):
    base = SINGULAR.get(word, word)
    if n == 1:
        return base
    if n == 2:
        # 2 takes the dual for the serving counter: «2 فردين» in the chip, the heading, the meta,
        # the og/twitter text and the JSON-LD. Other counters are left as they are on purpose.
        if word in DUAL.values():
            return word
        return DUAL["فرد"] if base == "فرد" else base
    if 3 <= n <= 10:
        return PLURAL[base]
    return base

def main():
    dry = "--dry-run" in sys.argv
    changes = []
    skipped = []
    for page in sorted(ROOT.rglob("*.html")):
        txt = page.read_text(encoding="utf-8")
        def sub(m):
            n = int(m.group(1))
            word = m.group(3)
            # «2 فردين» / «2 مكوّنين»: المثنى بيقول اتنين، فالرقم قبله زيادة.
            # النص بيبقى المثنى لوحده. الرقم بيتشال بس قدام مثنى، مش قدام أي كلمة تانية.
            if n == 2 and word in DUAL.values():
                changes.append((str(page.relative_to(ROOT)), m.group(0), word))
                return word
            # «2 أفراد» / «2 فرد» في النص بتبقى «فردين»
            if n == 2 and SINGULAR.get(word, word) == "فرد":
                changes.append((str(page.relative_to(ROOT)), m.group(0), "فردين"))
                return "فردين"
            want = wanted(n, word)
            if want is None:
                skipped.append((str(page.relative_to(ROOT)), n, word))
                return m.group(0)
            if want == word:
                return m.group(0)
            changes.append((str(page.relative_to(ROOT)), m.group(0), "%s%s%s" % (m.group(1), m.group(2), want)))
            return "%s%s%s" % (m.group(1), m.group(2), want)
        new = PAT.sub(sub, txt)
        def chip(m):
            n = ar2int(m.group(2))
            word = m.group(4)
            want = wanted(n, word)
            if want is None or want == word:
                return m.group(0)
            changes.append((str(page.relative_to(ROOT)), m.group(0), m.group(1) + m.group(2) + m.group(3) + want + m.group(5)))
            return m.group(1) + m.group(2) + m.group(3) + want + m.group(5)
        new = CHIP.sub(chip, new)
        # the noun went plural for 3-10, so its adjective has to agree: «8 مكوّنات أساسية»
        new = re.sub(r"مكوّنات أساسي(?!ة)", "مكوّنات أساسية", new)
        new = re.sub(r"مكونات أساسي(?!ة)", "مكونات أساسية", new)
        if new != txt and not dry:
            page.write_text(new, encoding="utf-8")
    print("plurals: %d rewrite(s)%s" % (len(changes), " (dry run, nothing written)" if dry else ""))
    for row in changes[:10]:
        print("   %s: «%s» -> «%s»" % row)
    if len(changes) > 10:
        print("   ... and %d more" % (len(changes) - 10))
    print("plurals: %d count(s) of 1 or 2 left for a human (the dual form is a choice, not a rule)" % len(skipped))
    for row in skipped[:10]:
        print("   %s: %d %s" % row)
    return 0

sys.exit(main())
