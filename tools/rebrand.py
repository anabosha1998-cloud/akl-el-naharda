#!/usr/bin/env python3
"""يغيّر اسم الموقع في كل نص بيطلع منه، ويقدر يتشغّل على أي شجرة جديدة بأمان (idempotent).

    python3 tools/rebrand.py            # يعرض اللي هيتغيّر
    python3 tools/rebrand.py --write    # يكتب

القاعدة: «ناكل إيه النهاردة» → «حلة وملح» في كل مكان، ما عدا:
  - سؤال الهيرو <h2 class="hero-q">ناكل إيه النهاردة؟</h2> (سؤال المنتج، مش الاسم)
  - أي حاجة جوه docs/ (مرآة بتتبني بـdeploy_docs)
  - الـURLs والـcanonical والـ@id (akl-el-naharda) — مش بتتلمس أصلاً لأنها لاتينية
وalternateName بيتشال خالص بدل ما يتغيّر.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD, NEW = "ناكل إيه النهاردة", "حلة وملح"
HERO = '<h2 class="hero-q">ناكل إيه النهاردة؟</h2>'
EXT = {".html", ".js", ".css", ".py", ".md"}
WRITE = "--write" in sys.argv
LOCKUP = "<b>ناكل إيه</b><i>النهاردة</i>"
name_re = re.compile(r"(?<![\u0621-\u064A\u0640])" + re.escape(OLD))

changed = total = 0
for dp, dn, fn in os.walk(ROOT):
    if os.path.relpath(dp, ROOT).split(os.sep)[0] in ("docs", ".git"):
        continue
    for f in fn:
        if f == "rebrand.py" or os.path.splitext(f)[1] not in EXT:
            continue
        p = os.path.join(dp, f)
        t = open(p, encoding="utf-8").read()
        o = t
        t = t.replace(LOCKUP, "<b>حلة</b><i>وملح</i>")
        t = re.sub(r',"alternateName":"[^"]*"', "", t)
        t = re.sub(r'"alternateName":\s*"[^"]*",\s*', "", t)
        masked = HERO in t
        if masked:
            t = t.replace(HERO, "\x00HERO\x00")
        t, k = name_re.subn(NEW, t)
        total += k
        if masked:
            t = t.replace("\x00HERO\x00", HERO)
        if t != o:
            changed += 1
            if WRITE:
                open(p, "w", encoding="utf-8").write(t)
print("rebrand: %d replacement(s) in %d file(s)%s" % (total, changed, "" if WRITE else " (dry run)"))
