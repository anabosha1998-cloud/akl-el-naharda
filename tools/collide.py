#!/usr/bin/env python3
"""Refuse to build a page for a dish the site already has.

Runs before the generator writes anything. Two dishes are the same dish when their titles match
after Arabic normalisation (tashkeel, tatweel, alef/ya/ta-marbuta forms, punctuation and spaces
removed), or when any alternate name given in the spec matches an existing title, or when the id
or the /r/<id>/ path is already taken. The comparison covers every recipe in data.js, every
section, not just the one the batch is going into.

A spec entry may carry "aka": ["اسم تاني", ...] for the other names people use for the dish.

    python3 tools/collide.py /tmp/gen_batch.json     # exit 1 on any collision

Pass --update when deliberately regenerating a recipe already in the spec's own id: the id/folder
check is skipped and a title match against that same id is allowed, so an edit can be rebuilt
without weakening the guard for a new dish.
"""
import json, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "assets/data.js"
ALIASES = ROOT / "audit/canonical-aliases.json"

TASHKEEL = re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = TASHKEEL.sub("", s)
    s = re.sub("[أإآٱ]", "ا", s)
    s = re.sub("[ىئ]", "ي", s)
    s = re.sub("[ةه]", "ه", s)
    s = re.sub("ؤ", "و", s)
    s = re.sub("[^\w]+", "", s, flags=re.UNICODE)
    return s.casefold()


def existing():
    txt = DATA.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, _ = json.JSONDecoder().raw_decode(txt[start:])
    rows = []
    for r in arr:
        rows.append({"id": r.get("id", ""), "t": r.get("t", ""), "c": r.get("cname") or r.get("c", "")})
    return rows


def aliases():
    if not ALIASES.exists():
        return []
    try:
        data = json.loads(ALIASES.read_text(encoding="utf-8"))
    except Exception:
        return []
    out = []
    if isinstance(data, dict):
        for k, v in data.items():
            out += [k, v if isinstance(v, str) else ""]
    return [x for x in out if x]


def main():
    if len(sys.argv) < 2:
        print("usage: collide.py <spec.json>")
        return 2
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    update = "--update" in sys.argv
    rows = existing()
    by_title = {norm(r["t"]): r for r in rows}
    by_id = {r["id"]: r for r in rows}
    alias_norms = {norm(a) for a in aliases()}
    bad = []
    for rec in spec:
        rid, title = rec.get("id", ""), rec.get("t", "")
        names = [title] + list(rec.get("aka") or [])
        if rid in by_id and not update:
            bad.append((rid, "id already used by «%s» (%s)" % (by_id[rid]["t"], by_id[rid]["c"])))
        elif (ROOT / "r" / rid).exists() and not update:
            bad.append((rid, "folder /r/%s/ already exists" % rid))
        for n in names:
            hit = by_title.get(norm(n))
            if hit and hit["id"] != rid:
                bad.append((rid, "title «%s» is already on the site as «%s» (%s, /r/%s/)"
                            % (n, hit["t"], hit["c"], hit["id"])))
            if norm(n) in alias_norms:
                bad.append((rid, "name «%s» is a known alternate spelling of an existing dish" % n))
    if bad:
        print("collide: REFUSING %d recipe(s)" % len(bad))
        for rid, why in bad:
            print("   %s: %s" % (rid, why))
        return 1
    print("collide: %d recipe(s) clear against %d existing titles" % (len(spec), len(rows)))
    return 0


sys.exit(main())
