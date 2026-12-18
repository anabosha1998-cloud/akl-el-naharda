#!/usr/bin/env python3
"""يشيل وصفة من الكتالوج بسبب مسجّل، ويمسحها من كل مكان: الصفحة، data.js، الـsitemap، وبطاقات الأقسام.

السجل المتتبَّع: audit/withdrawn.json — الصفحة، السبب، التاريخ، والكوميت. والـgate بيقراه (مع
audit-verdicts.json) ويفشل لو حاجة من الوصفة فضلت في البناء.

    python3 tools/withdraw.py --id zaytoun-mashwi-mokhallal --reason "..." [--dry-run]
"""
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "audit" / "withdrawn.json"


def main():
    args = sys.argv[1:]
    if "--id" not in args:
        print("usage: withdraw.py --id <page> --reason <text> [--dry-run]")
        return 2
    pid = args[args.index("--id") + 1]
    reason = args[args.index("--reason") + 1] if "--reason" in args else ""
    dry = "--dry-run" in args
    removed = []

    # 1) الصفحة
    for base in (ROOT / "r", ROOT / "docs" / "r"):
        d = base / pid
        if d.exists():
            removed.append(str(d.relative_to(ROOT)))
            if not dry:
                for f in sorted(d.rglob("*"), reverse=True):
                    f.unlink() if f.is_file() else f.rmdir()
                d.rmdir()

    # 2) data.js (الأصل والمِرر) — إزالة السجل بتحليل JSON
    for path in (ROOT / "assets" / "data.js", ROOT / "docs" / "assets" / "data.js"):
        if not path.exists():
            continue
        txt = path.read_text(encoding="utf-8")
        start = txt.index("[", txt.index("window.RECIPES"))
        arr, end = json.JSONDecoder().raw_decode(txt[start:])
        tail = txt[start + end:]
        keep = [r for r in arr if r.get("id") != pid]
        if len(keep) != len(arr):
            removed.append("%s: record %s" % (path.relative_to(ROOT), pid))
            if not dry:
                body = "window.RECIPES = " + json.dumps(keep, ensure_ascii=False, separators=(",", ":")) + tail
                path.write_text(body, encoding="utf-8")

    # 3) sitemap
    sm = ROOT / "sitemap.xml"
    if sm.exists():
        txt = sm.read_text(encoding="utf-8")
        lines = [l for l in txt.splitlines(True) if "/r/%s/" % pid not in l]
        if len(lines) != len(txt.splitlines(True)):
            removed.append("sitemap.xml: %d line(s)" % (len(txt.splitlines(True)) - len(lines)))
            if not dry:
                sm.write_text("".join(lines), encoding="utf-8")

    # 4) بطاقات الأقسام والروابط الداخلية
    for f in (list(ROOT.glob("*/index.html")) + [ROOT / "index.html"] + list((ROOT / "docs").glob("*/index.html"))
              + list(ROOT.glob("r/*/index.html")) + list((ROOT / "docs" / "r").glob("*/index.html"))):
        if not f.exists():
            continue
        txt = f.read_text(encoding="utf-8")
        if "/r/%s/" % pid not in txt:
            continue
        new = re.sub(r'<a class="rcard" href="[^"]*r/%s/".*?</a>\s*' % re.escape(pid), "", txt, flags=re.S)
        new = re.sub(r'<a [^>]*href="[^"]*r/%s/"[^>]*>.*?</a>\s*' % re.escape(pid), "", new, flags=re.S)
        if new != txt:
            removed.append(str(f.relative_to(ROOT)))
            if not dry:
                f.write_text(new, encoding="utf-8")

    # 5) السجل المتتبَّع
    if not dry:
        data = json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {
            "_note": "وصفات اتشالت من الكتالوج: الصفحة، السبب، التاريخ، والكوميت. الـgate بيفشل لو أي أثر منها فضل في البناء.",
            "entries": []}
        if not any(e["page"] == pid for e in data["entries"]):
            data["entries"].append({"page": pid, "reason": reason,
                                        "date": datetime.date.today().isoformat()})
        LEDGER.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        # سجل البوابة بياخد قايمة الشيل من نفس الملف
        rec = ROOT / "audit" / "gate-record.json"
        if rec.exists():
            r = json.loads(rec.read_text(encoding="utf-8"))
            r["withdrawn"] = sorted(e["page"] for e in data["entries"])
            rec.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print("ledger: %d withdrawn" % len(data["entries"]))
    print(("would remove: " if dry else "removed: ") + ", ".join(removed) if removed else "nothing found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
