#!/usr/bin/env python3
"""يفشل لو وصفة فيها لحمة أو سمك أو فراخ وخطوة طهيها من غير معيار استواء مكتوب.

المعيار لازم يكون مقيس (درجة حرارة داخلية) أو علامة ظاهرة (لون دهبي، اللحم مش شفاف وبيتفك بالشوكة،
الجمبري وردي، اللحمة تتفك من العضم، اختفاء الدماء الحمرا). «لحد ما يستوي» لوحدها مش معيار.

المرحلة الحالية: الفحص بيمشي على الوصفات الجديدة بس. الوصفات القديمة اللي لسه مالهاش معيار مسجّلة في
audit/doneness-baseline.json (صفحة + الخطوة)، وبتتطبع كتحذير لحد ما تتصلح واحدة واحدة. أي وصفة مش في
القاعدة ومالهاش معيار بتفشل. لما القاعدة تفضى، الفحص بيبقى على الكل.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for i, a in enumerate(sys.argv):
    if a == "--root" and i + 1 < len(sys.argv):
        ROOT = pathlib.Path(sys.argv[i + 1]).resolve()

MEAT = re.compile(r"فراخ|دجاج|دجاجة|لحم|لحمة|كبدة|حمام|سمك|فيليه|جمبري|روبيان|كفتة|سجق|"
                  r"كوارع|كرشة|أرنب|ارنب|بفتيك|(?:^|\s)بط(?:ة)?(?:\s|$)|موزة")
BARE = re.compile(r"لحد ما (?:يستوي|تستوي|ينضج|تنضج|يستووا|تنضجوا)")
CRIT = re.compile(r"\d+\s*(?:درجة|°)|دهبي|ذهبي|لون|شفاف|متماسك|يتماسك|بالشوكة|بيتفك|يتفتّت|"
                  r"يتحرك|تتحرك|ينفصل|وردي|أبيض|عصارة|عصيرها|سائل|سايل|صافي|مقرمش|بخار|من العضم|من العضم")


def baseline():
    try:
        d = json.loads((ROOT / "audit" / "doneness-baseline.json").read_text(encoding="utf-8"))
        return [(e["page"], e["step"]) for e in d.get("entries", [])]
    except Exception:
        return []


def main():
    base = baseline()
    fails, known = [], []
    n = 0
    for p in sorted((ROOT / "r").glob("*/index.html")):
        rid = p.parent.name
        h = p.read_text(encoding="utf-8")
        mo = re.search(r'<ol class="steps">(.*?)</ol>', h, re.S)
        if not mo:
            continue
        steps = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
                 for x in re.findall(r"<li[^>]*>(.*?)</li>", mo.group(1), re.S)]
        ings = " ".join(re.findall(r'<span class="ing-n">(.*?)</span>', h, re.S))
        if not MEAT.search(ings):
            continue
        n += 1
        for s in steps:
            if not (BARE.search(s) and MEAT.search(s)):
                continue
            if CRIT.search(s):
                continue
            if any(rid == p and s.startswith(st) for p, st in base):
                known.append("%s: %s" % (rid, s[:70]))
            else:
                fails.append("%s: cooking step has no doneness criterion: %s" % (rid, s[:80]))
    for k in known:
        print("baseline (still open): %s" % k)
    for f in fails[:20]:
        print("FAIL doneness %s" % f)
    print("donenesscheck: %d recipe(s) with meat/fish checked, %d new failure(s), %d grandfathered"
          % (n, len(fails), len(known)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
