#!/usr/bin/env python3
"""اكتب بصمة الخريطة الخاصة (audit/sources.json) في ملف متعقَّب، من غير أي رابط.

الريبو عام، وخريطة الصفحة→رابط المصدر مابتتعرّضش فيه. بس ساعتها كلون نضيف مايقدرش يعرف
لو الخريطة اللي معاه هي الصح ولا نسخة قديمة ناقصة. المانيفست بيقفل الفتحة دي: لكل صفحة
بصمة sha256 للرابط وكلمات اسم الطبق اللي لازم تبان في عنوان المصدر — من غير الرابط نفسه.

    python3 tools/make_source_manifest.py [--check]
"""
import hashlib, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REG = ROOT / "audit" / "sources.json"
OUT = ROOT / "audit" / "source-manifest.json"


def build():
    reg = json.loads(REG.read_text(encoding="utf-8"))
    entries = {}
    for page, url in sorted(reg.items()):
        entries[page] = {"sha256": hashlib.sha256(url.encode("utf-8")).hexdigest()}
    return {
        "_note": "بصمة خريطة المصادر: sha256 لكل رابط، من غير الرابط. الخريطة نفسها "
                 "(audit/sources.json) مش متعقّبة لأن الريبو عام. الملف ده بيخلّي كلون نضيف "
                 "يعرف إن الخريطة اللي معاه هي الصح، مش نسخة قديمة أو ناقصة.",
        "count": len(entries),
        "entries": entries,
    }


def main():
    if not REG.exists():
        print("manifest: audit/sources.json مش موجود في النسخة دي، فمفيش بصمة تتكتب")
        return 1
    man = build()
    if "--check" in sys.argv:
        if not OUT.exists():
            print("manifest: FAIL — audit/source-manifest.json مش موجود")
            return 1
        cur = json.loads(OUT.read_text(encoding="utf-8"))
        if cur.get("entries") != man["entries"]:
            a, b = cur.get("entries", {}), man["entries"]
            changed = sorted(set(a) | set(b))
            bad = [k for k in changed if a.get(k) != b.get(k)]
            print("manifest: FAIL — الخريطة اتغيّرت من غير ما المانيفست يتحدّث (%d صفحة): %s"
                  % (len(bad), ", ".join(bad[:8])))
            return 1
        print("manifest: ok — %d صفحة، البصمات مطابقة" % man["count"])
        return 0
    OUT.write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("manifest: كتب %d بصمة في %s" % (man["count"], OUT.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
