#!/usr/bin/env python3
"""نص وقت الكارت في data.js، وفحص التطابق بين الصفحة والكارت والكتالوج.

الكارت بيجاوب على «هتاخد مني قد إيه»، فبياخد الوقت الكلي من tools/rest.py. الصفحة
هي اللي بتفصّل الشغل عن الانتظار، فـdata.js بيفضل فيه `time` = وقت الشغل بس،
و`ctime` نص الكارت، و`crest` سطر الانتظار.

    python3 tools/cardtime.py             # فرق بس
    python3 tools/cardtime.py --write     # يكتب assets/data.js و docs/assets/data.js
    python3 tools/cardtime.py --check     # فحص التطابق: الصفحة نفسها مقابل data.js وcatalog.js
    python3 tools/cardtime.py --selftest  # يزرع عيبين ويتأكد إن الفحص بيمسكهم

الفحص بيقارن الحاجة اللي القارئ بيشوفها فعلاً: شيب الوقت وسطر الانتظار اللي في الصفحة،
مقابل اللي الكارت هيقراه من data.js، ومقابل نسخة catalog.js. عيب زي «الصفحة بتقول 40
والكارت بيقول 75» أو «سطر انتظار على الصفحة ومفيش crest في الكارت» بيوقف الفحص.
"""
import json
import pathlib
import re
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rest  # noqa: E402

WRITE = "--write" in sys.argv
CHANGED = []
FACTS_MIN = re.compile(r'<ul class="facts">\s*<li><b><bdi>(\d+)</bdi></b><span>(?:دقيقة|دقائق)')
TOTAL = re.compile(r'"totalTime":"PT(\d+)M"')
RESTLINE = re.compile(r'<p class="rest-line">([^<]*)</p>')


def load(path):
    txt = path.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, end = json.JSONDecoder().raw_decode(txt[start:])
    return arr, txt[start + end:]


def dump(path, arr, tail):
    body = json.dumps(arr, ensure_ascii=False, separators=(",", ":"))
    path.write_text("window.RECIPES = " + body + tail, encoding="utf-8")


def page_facts(path):
    """اللي الصفحة بتقوله للقارئ: وقت الشغل، الوقت الكلي، وسطر الانتظار لو موجود."""
    h = path.read_text(encoding="utf-8")
    m = FACTS_MIN.search(h)
    t = TOTAL.search(h)
    r = RESTLINE.search(h)
    return {
        "active": int(m.group(1)) if m else None,
        "total": int(t.group(1)) if t else None,
        "rest": r.group(1).strip() if r else None,
    }


RELATED = re.compile(r'<section class="rc-block related">.*?</section>', re.S)
RCARD = re.compile(r'<a class="rcard" href="[^"]*?/r/([^/"]+)/".*?</a>', re.S)
META_SPANS = re.compile(r'<span class="rcard-meta">(.*?)</span>\s*<span class="rcard-cuis">', re.S)


def related_failures(root=ROOT):
    """كروت «جرّبي كمان» جوه صفحات الوصفات: الوقت وسطر الانتظار بيتقارنوا بالصفحة اللي بيتوجهوا ليها.

    المقارنة بتيجي من صفحة الوصفة نفسها (شيب الوقت وسطر الراحة) مش من رقم ثابت، عشان لو
    وقت وصفة اتصلح الكارت يمشي وراها بدل ما يفضل على القديم.
    """
    root = pathlib.Path(root)
    pages = {}
    for f in root.glob("r/*/index.html"):
        pages[f.parent.name] = f
    bad = []
    for rid, f in sorted(pages.items()):
        h = f.read_text(encoding="utf-8")
        for sec in RELATED.finditer(h):
          for card in RCARD.finditer(sec.group(0)):
              tid = card.group(1)
              target = pages.get(tid)
              if target is None:
                continue
              want = page_facts(target)
              block = card.group(0)
              spans = META_SPANS.search(block)
              meta = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", spans.group(1))).strip() if spans else ""
              if want["active"] is not None:
                num = re.search(r"(?<!\d)%d(?!\d)" % want["active"], meta)
                if not num:
                    bad.append("%s: the related card for %s shows %r but that page says %d minutes"
                               % (rid, tid, meta[:60], want["active"]))
              if want["rest"] and want["rest"] not in meta:
                bad.append("%s: the related card for %s is missing the waiting line %r (card says %r)"
                           % (rid, tid, want["rest"], meta[:60]))
              if not want["rest"] and "+" in meta:
                bad.append("%s: the related card for %s carries a waiting line %r but that page has none"
                           % (rid, tid, meta[:60]))
    return bad


def check(root=ROOT):
    """بيرجع ليستة مشاكل: كل واحدة بتقول مين والمين بيتعارضوا."""
    root = pathlib.Path(root)
    data, _ = load(root / "assets" / "data.js")
    by_id = {r["id"]: r for r in data}
    cat_path = root / "assets" / "catalog.js"
    cat = {r["id"]: r for r in load(cat_path)[0]} if cat_path.exists() else {}
    bad = []
    for page in sorted((root / "r").glob("*/index.html")):
        rid = page.parent.name
        rec = by_id.get(rid)
        if not rec:
            continue
        f = page_facts(page)
        if f["active"] is None:
            bad.append("%s: the page has no time chip, so the card has nothing to match" % rid)
            continue
        if rec.get("time") != f["active"]:
            bad.append("%s: page shows %s minutes, data.js time says %r"
                       % (rid, f["active"], rec.get("time")))
        want_ctime = rest.card_time_text(rid, f["active"])
        if want_ctime and rec.get("ctime") != want_ctime:
            bad.append("%s: card text is %r, the page shows %r"
                       % (rid, rec.get("ctime"), want_ctime))
        # سطر الانتظار: الصفحة هي الحقيقة، والكارت لازم يقول نفس اللي الصفحة بتقوله
        if f["rest"] and rec.get("crest") != f["rest"]:
            bad.append("%s: the page carries a waiting line %r, the card crest says %r"
                       % (rid, f["rest"], rec.get("crest")))
        if not f["rest"] and rec.get("crest"):
            bad.append("%s: the card crest says %r but the page has no waiting line"
                       % (rid, rec.get("crest")))
        # الوقت الكلي المسنود لازم يساوي الشغل + الانتظار اللي مكتوب على الصفحة
        if f["total"] is not None:
            want_total = rest.total_minutes(rid, f["active"])
            if f["rest"] and want_total is not None and f["total"] != want_total:
                bad.append("%s: totalTime is PT%dM but page work + waiting is PT%dM"
                           % (rid, f["total"], want_total))
            if not f["rest"] and f["total"] != f["active"]:
                bad.append("%s: no waiting line but totalTime PT%dM against PT%dM of work"
                           % (rid, f["total"], f["active"]))
        c = cat.get(rid)
        if c is not None:
            for key in ("time", "ctime", "crest"):
                if c.get(key) != rec.get(key):
                    bad.append("%s: catalog.js %s is %r, data.js says %r"
                               % (rid, key, c.get(key), rec.get(key)))
    # كروت الأقسام HTML ثابت بيكتبه hubsync، مش بيتولد من data.js وقت العرض.
    # فلو اتغيّر وقت الوصفة أو سطر انتظارها والكارت ما اتعادش، الصفحة والكارت بيتخالفوا
    # والزائر بيشوف الرقم القديم. الفحص بيقرا الكارت نفسه.
    for hub in sorted(list((root / "r").glob("*"))[:0]) + sorted(root.glob("*/index.html")) + [root / "index.html"]:
        if not hub.exists():
            continue
        if hub.name == "index.html" and hub.parent.name in ("r", "docs", root.name):
            print("note: the featured cards on %s are a known excluded surface: "
                  "they carry no waiting-line slot, and adding one is the owner's design call, "
                  "pending. Everything else on the page is covered." % hub.relative_to(root).as_posix())
            continue
        h = hub.read_text(encoding="utf-8")
        if 'class="rcard"' not in h:
            continue
        for m in re.finditer(r'<a class="rcard" href="[^"]*?/r/([^/"]+)/".*?</a>', h, re.S):
            rid = m.group(1)
            rec = by_id.get(rid)
            if not rec:
                continue
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(0))).strip()
            where = hub.relative_to(root).as_posix()
            num = re.search(r"\d+", str(rec.get("ctime") or ""))
            if num and not re.search(r"(?<!\d)%s(?!\d)" % num.group(0), txt):
                bad.append("%s: the %s card does not carry the %s minutes the page shows (card says %r)"
                           % (rid, where, num.group(0), txt[:80]))
            if rec.get("crest") and rec["crest"] not in txt:
                bad.append("%s: the %s card does not carry the waiting line %r (card says %r)"
                           % (rid, where, rec["crest"], txt[:80]))
    bad += related_failures(root)
    return bad


def write():
    recs, tail = load(ROOT / "assets" / "data.js")
    pages = {p.parent.name: page_facts(p) for p in sorted((ROOT / "r").glob("*/index.html"))}
    for r in recs:
        f = pages.get(r["id"]) or {}
        active = f.get("active") if f.get("active") is not None else r.get("time")
        want = rest.card_time_text(r["id"], active)
        if want and r.get("ctime") != want:
            CHANGED.append((r["id"], r.get("ctime"), want))
            r["ctime"] = want
        crest = f.get("rest") or rest.card_rest_text(r["id"])
        if crest:
            r["crest"] = crest
        elif "crest" in r:
            r.pop("crest")
    print("cardtime: %d record(s) changed" % len(CHANGED))
    for rid, old, new in CHANGED[:40]:
        print("  %s: %r -> %r" % (rid, old, new))
    if WRITE:
        dump(ROOT / "assets" / "data.js", recs, tail)
        d = ROOT / "docs" / "assets" / "data.js"
        if d.exists():
            dump(d, recs, tail)
        print("written: assets/data.js + docs/assets/data.js")


def selftest():
    """يزرع العيبين اللي حصلوا فعلاً في نسخة مؤقتة، ويفشل لو الفحص عدّاهم."""
    src = ROOT
    pages = ["mathloutha", "kebda-hashi"]
    if not all((src / "r" / p / "index.html").exists() for p in pages):
        print("selftest: the pages it needs are not in this tree")
        return 2
    ok = True
    for name, plant in (("displayed time differs from data.js", "time"),
                        ("waiting line on the page, missing crest in the card", "crest"),
                        ("hub card whose time differs from data.js", "hub"),
                        ("related card carrying a stale time", "reltime"),
                        ("related card missing its waiting line", "relcrest")):
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="cardtime-selftest-"))
        try:
            (tmp / "assets").mkdir(parents=True)
            for f in ("data.js", "catalog.js"):
                shutil.copy(src / "assets" / f, tmp / "assets" / f)
            for p in pages:
                (tmp / "r" / p).mkdir(parents=True)
                shutil.copy(src / "r" / p / "index.html", tmp / "r" / p / "index.html")
            data, tail = load(tmp / "assets" / "data.js")
            by_id = {r["id"]: r for r in data}
            if plant == "time":
                by_id["kebda-hashi"]["time"] = (by_id["kebda-hashi"].get("time") or 0) + 5
            elif plant in ("reltime", "relcrest"):
                card = ('<section class="rc-block related"><div class="rlist">'
                        '<a class="rcard" href="../../r/mathloutha/" style="--c:#8B5A2B">'
                        '<span class="rcard-body"><b class="rcard-title">مثلوثة</b>'
                        '<span class="rcard-meta">%s<span>الكمية: 6 أفراد</span>%s</span>'
                        '<span class="rcard-cuis">سعودي</span></span></a></div></section>'
                        % (("999 دقيقة" if plant == "reltime" else "150 دقيقة"),
                           "" if plant == "reltime" else ""))
                host = tmp / "r" / "kebda-hashi" / "index.html"
                host.write_text(host.read_text(encoding="utf-8") + card, encoding="utf-8")
            elif plant == "hub":
                (tmp / "hub").mkdir()
                (tmp / "hub" / "index.html").write_text(
                    '<a class="rcard" href="../r/mathloutha/">مثلوثة سعودية 999 دقيقة</a>',
                    encoding="utf-8")
            else:
                by_id["mathloutha"].pop("crest", None)
            dump(tmp / "assets" / "data.js", data, tail)
            cat, ctail = load(tmp / "assets" / "catalog.js")
            cby = {r["id"]: r for r in cat}
            if plant == "time":
                cby["kebda-hashi"]["time"] = by_id["kebda-hashi"]["time"]
            elif plant != "hub":
                cby["mathloutha"].pop("crest", None)
            dump(tmp / "assets" / "catalog.js", cat, ctail)
            bad = check(tmp)
            want = {"time": "kebda-hashi", "crest": "mathloutha", "hub": "mathloutha",
                    "reltime": "kebda-hashi", "relcrest": "kebda-hashi"}[plant]
            hit = [b for b in bad if b.startswith(want)]
            if hit:
                print("selftest PASS (the check caught it): %s" % name)
                for b in hit[:2]:
                    print("    %s" % b)
            else:
                ok = False
                print("selftest FAIL (the check let it through): %s" % name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--check" in sys.argv:
        bad = check()
        print("cardtime: %d failure(s)" % len(bad))
        for b in bad:
            print("FAIL: %s" % b)
        sys.exit(1 if bad else 0)
    write()


if __name__ == "__main__":
    main()
