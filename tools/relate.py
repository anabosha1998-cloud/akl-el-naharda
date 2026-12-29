#!/usr/bin/env python3
"""Rewrite the «جرّبي كمان» block on every recipe page: same section first, then the
closest neighbour section, Egyptian trio only when nothing better is left."""
import json, re, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# closest neighbours, in order, for a thin section
NEIGHBOURS = {
    "saudi":   ["saudi-helw", "lubnani", "iraqi", "masry"],
    "saudi-helw": ["helw", "saudi", "lubnani"],
    "lubnani": ["saudi", "iraqi", "masry"],
    "iraqi":   ["saudi", "lubnani", "masry"],
    "masry":   ["lubnani", "saudi", "iraqi"],
    "faransi": ["italy", "masry"],
    "italy":   ["faransi", "masry"],
    "helw":    ["saudi-helw", "masry", "snacks"],
    "snacks":  ["masry", "helw"],
    "turath":  ["masry", "helw"],
}
FALLBACK = ["koshari", "bamia", "molokhia"]
WANT = 3

# نوع الطبق: بعض الأطباق نوعها قليل في قسمها، فترتيب القسم لوحده بيديها جارة غريبة.
# الجنوبي (نجران/جازان/عسير) والطبق اللي العجين هو أساسه (خبز/معجنات/فطير) بيدوّروا على نوعهم الأول.
SOUTHERN = {"نجران", "نجراني", "جازان", "جازاني", "عسير", "عسيري", "جنوبي", "تهامة", "باحة", "باحي"}
DOUGHY = {"خبز", "معجنات", "عجين", "فطير", "مخبوزات", "معجن"}
RARE_CAP = 10
# النوع ده بيصلّح عيب في الأقسام العربية بس (جنوبي بيشاور أرز، عجين بيشاور أي حاجة).
# الأقسام الأجنبية (إيطالي/فرنسي) سايبينها على ترتيب القسم، لأن النوع ما بيحسّنهاش.
ARABIC_SLUGS = {"masry", "helw", "saudi", "saudi-helw", "lubnani", "iraqi", "turath"}          # النوع يعتبر قليل لو عدد أفراده في القسم 10 أو أقل
SWEET = {"حلو", "حلويات", "تحلية", "حلى"}


def sweet(rec):
    return bool(SWEET & set(rec.get("tags") or []))


MIN_RE = re.compile(r"^(\d+)\s*دقيقة$")


def mins_txt(txt):
    """«10 دقيقة» غلط: من 3 لـ10 «دقائق»، وفوق العشرة «دقيقة»."""
    m = MIN_RE.match(str(txt).strip())
    if not m:
        return str(txt)
    n = int(m.group(1))
    if 3 <= n <= 10:
        return "%d دقائق" % n
    if n == 2:
        return "دقيقتين"
    return "%d دقيقة" % n


def serve_txt(serves):
    # «2 أفراد» غلط: اتنين بتتكتب «فردين» من غير رقم.
    # وفوق العشرة الجمع بيتكسر: «12 أفراد» غلط، الصح «12 فرد» (نفس قاعدة المكوّنات).
    if isinstance(serves, int):
        if serves == 2:
            return "فردين"
        if 3 <= serves <= 10:
            return "%d أفراد" % serves
        return "%d فرد" % serves
    return str(serves)


def rcard(rid, title, time, serves, cname, color="#D7442B", crest=None):
    return ('<a class="rcard" href="../../r/%s/" style="--c:%s">\n'
            '  <span class="rcard-emoji" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 18h28a14 14 0 0 1-28 0Zm8-5q-2-3 0-7m6 7q-2-3 0-8m6 8q-2-3 0-7m-14 25h16" stroke-linecap="round" stroke-linejoin="round"/></svg></span>\n'
            '  <span class="rcard-body">\n'
            '    <b class="rcard-title">%s</b>\n'
            '    <span class="rcard-meta">\n'
            '      <span>%s</span>\n      <span>الكمية: %s</span>%s\n'
            '    </span>\n    <span class="rcard-cuis">%s</span>\n  </span>\n'
            '  <button class="fav-btn" data-fav="%s" aria-label="أضيفي للمفضلة" type="button">♡</button>\n</a>' %
            (rid, color, title, time, serve_txt(serves), ('\n      <span>%s</span>' % crest) if crest else '', cname, rid))


def kinds(rec):
    """أنواع الطبق اللي بتحدد جيرانه: southern / pastry."""
    tags = set(rec.get("tags") or [])
    k = set()
    if tags & SOUTHERN:
        k.add("southern")
    if tags & DOUGHY:
        k.add("pastry")
    return k


def pick(rec, pool_by_id, all_recs):
    """Same section, then neighbour sections, then the Egyptian trio, then anything.

    لو السبيك سمّى كروت «جرّبي كمان» بنفسه، دي بتكسب — عشان إعادة التوليد ماتستبدلش اختيار
    محرّر باختيار آلي."""
    _want = [i for i in (rec.get("related") or []) if i and i != rec["id"]]
    if _want:
        _explicit = [pool_by_id[i] for i in _want if i in pool_by_id][:WANT]
        if _explicit:
            return _explicit
    tags = set(rec.get("ingTags") or [])
    chosen, seen = [], {rec["id"]}

    def take(rids, limit=WANT):
        scored = []
        for r in rids:
            if r["id"] in seen:
                continue
            pen = 50 if sweet(r) != sweet(rec) else 0
            pen += 100 if (r.get("slug") == "helw" and rec.get("slug") != "helw") else 0
            scored.append((pen - len(tags & set(r.get("ingTags") or [])), r["id"], r))
        scored.sort(key=lambda t: (t[0], t[1]))
        for _, _, r in scored:
            if len(chosen) < limit and r["id"] not in seen:
                chosen.append(r)
                seen.add(r["id"])

    mine = kinds(rec) if rec.get("slug") in ARABIC_SLUGS else set()
    if mine:
        section = [r for r in all_recs if r.get("slug") == rec.get("slug")]
        if any(sum(1 for r in section if k in kinds(r)) <= RARE_CAP for k in mine):
            # النوع لوحده مش كفاية: الحلو مايقعدش جنب المالح، حتى لو الاتنين عجين.
            same = lambda r: bool(mine & kinds(r)) and sweet(r) == sweet(rec)
            take([r for r in all_recs if r["id"] != rec["id"] and same(r) and r.get("c") == rec.get("c")], 2)
            if len(chosen) < 2:
                take([r for r in all_recs if r["id"] != rec["id"] and same(r)], 2)

    take([r for r in all_recs if r.get("slug") == rec.get("slug")])
    for slug in NEIGHBOURS.get(rec.get("slug"), ["masry"]):
        if len(chosen) >= WANT:
            break
        take([r for r in all_recs if r.get("slug") == slug])
    if len(chosen) < WANT:
        take([pool_by_id[i] for i in FALLBACK if i in pool_by_id])
    if len(chosen) < WANT:
        take(all_recs)
    return chosen


def main():
    src = (ROOT / "assets/data.js").read_text(encoding="utf-8")
    recs = json.loads(src.split("window.RECIPES = ", 1)[1].split(";\n", 1)[0])
    by_id = {r["id"]: r for r in recs}
    changed = same = 0
    for rec in recs:
        p = ROOT / "r" / rec["id"] / "index.html"
        if not p.exists():
            continue
        html = p.read_text(encoding="utf-8")
        m = re.search(r'<section class="rc-block related">.*?</section>', html, re.S)
        if not m:
            continue
        picks = pick(rec, by_id, recs)
        cards = "\n".join(rcard(x["id"], x["t"], mins_txt(x.get("ctime") or ("%d دقيقة" % x["time"])), x["serves"], x["cname"], x.get("color", "#D7442B"), x.get("crest")) for x in picks)
        head = re.search(r'<h2>.*?</h2>', m.group(0), re.S)
        block = ('<section class="rc-block related">\n    %s\n    <div class="rlist">\n%s\n    </div>\n  </section>'
                 % (head.group(0) if head else "<h2>جرّبي كمان</h2>", cards))
        new = html[:m.start()] + block + html[m.end():]
        if new != html:
            p.write_text(new, encoding="utf-8")
            changed += 1
        else:
            same += 1
    print("relate: %d page(s) rewritten, %d already right" % (changed, same))


def selftest():
    """قواعد نص الكارت بتتحقق هنا، مش بعد ما الصفحة تتكتب."""
    bad = []
    for n, want in [(2, "فردين"), (3, "3 أفراد"), (10, "10 أفراد"), (11, "11 فرد"), (12, "12 فرد")]:
        got = serve_txt(n)
        if got != want:
            bad.append("serve_txt(%d) = %r, wanted %r" % (n, got, want))
    for txt, want in [("2 دقيقة", "دقيقتين"), ("3 دقيقة", "3 دقائق"), ("10 دقيقة", "10 دقائق"),
                      ("11 دقيقة", "11 دقيقة"), ("100 دقيقة", "100 دقيقة")]:
        got = mins_txt(txt)
        if got != want:
            bad.append("mins_txt(%r) = %r, wanted %r" % (txt, got, want))
    card = rcard("x", "طبق", mins_txt("10 دقيقة"), 12, "سعودي")
    for needle in ("10 دقائق", "12 فرد"):
        if needle not in card:
            bad.append("card text is missing %r" % needle)
    for b in bad:
        print("FAIL relate selftest: %s" % b)
    if not bad:
        print("relate selftest: card counts and minutes follow the Arabic plural rule")
    return not bad


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    main()
