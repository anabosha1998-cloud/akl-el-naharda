#!/usr/bin/env python3
"""يفشل لو فيه غلطة إملائية في نص الصفحة اللي القارئ بيشوفه أو في الـJSON-LD اللي جوجل بيقراه.

المراجعة (15 ديسمبر 2026) لقت «والنبتة الخضراءء» في JSON-LD صفحة الثومية: النص الظاهر كان سليم
والداتا المنظمة لأ. عشان كده الشيك بيقرا الاتنين، مش الظاهر بس.

القواعد (عالية الدقة، عشان الشيك ما يبقاش ضوضاء):
  - همزة أو تاء مربوطة أو ألف مقصورة مكررة: ءء، اءء، أأ، إإ، ؤؤ، ئئ، ةة، ىى
  - مسافتين ورا بعض
  - حرف لاتيني ملزوق جوه كلمة عربية
  - خطوة أو نصيحة مش منتهية بنقطة أو علامة استفهام
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for i, a in enumerate(sys.argv):
    if a == "--root" and i + 1 < len(sys.argv):
        ROOT = pathlib.Path(sys.argv[i + 1]).resolve()

AR = "\u0621-\u064A"
BAD_HAMZA = re.compile(r"ءء|اءء|أأ|إإ|ؤؤ|ئئ|ةة|ىى")
GLUED_LATIN = re.compile(r"[%s][A-Za-z]|[A-Za-z][%s]" % (AR, AR))
DOUBLE_SPACE = re.compile(r"\S[ \t]{2,}\S")


def article(html):
    m = re.search(r'<article class="recipe".*?</article>', html, re.S)
    return m.group(0) if m else html


def visible(html):
    h = re.sub(r"<(script|style).*?</\1>", " ", html, flags=re.S)
    return re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", " ", h))


def ld_strings(html):
    out = []
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except Exception:
            out.append(block)
            continue

        def walk(x):
            if isinstance(x, str):
                out.append(x)
            elif isinstance(x, dict):
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(data)
    return out


def scan(text, where, rid, fails):
    if not text:
        return
    if DOUBLE_SPACE.search(text):
        fails.append((rid, "%s: double space" % where))
    for m in BAD_HAMZA.finditer(text):
        fails.append((rid, "%s: extra hamza/letter «%s»" % (where, text[max(0, m.start() - 14):m.end() + 8])))
    for m in GLUED_LATIN.finditer(text):
        fails.append((rid, "%s: latin glued to arabic «%s»" % (where, text[max(0, m.start() - 10):m.end() + 6])))


def sentencecheck(texts, rid, fails):
    for s in texts:
        s = (s or "").strip()
        if len(s) < 12:
            continue
        if not re.search(r"[.؟!]$", s):
            fails.append((rid, "unfinished sentence: " + s[-40:]))


def check(root=None):
    root = root or ROOT
    fails = []
    n = 0
    for page in sorted((root / "r").glob("*/index.html")):
        rid = page.parent.name
        html = page.read_text(encoding="utf-8")
        n += 1
        scan(visible(article(html)), "visible", rid, fails)
        for s in ld_strings(html):
            scan(s, "json-ld", rid, fails)
        m = re.search(r'<ol class="steps">(.*?)</ol>', html, re.S)
        if m:
            steps = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
                     for x in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S)]
            sentencecheck(steps, rid, fails)
        t = re.search(r'<section class="tip"[^>]*>(.*?)</section>', html, re.S)
        if t:
            body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t.group(1))).strip()
            body = re.sub(r"^نصيحة المطبخ\s*", "", body)
            sentencecheck([body], rid, fails)
    seen, uniq = set(), []
    for rid, why in fails:
        if (rid, why) in seen:
            continue
        seen.add((rid, why))
        uniq.append((rid, why))
    return n, uniq


def main():
    n, fails = check()
    for rid, why in fails[:40]:
        print("FAIL %-30s %s" % (rid, why))
    print("spellcheck: %d page(s) checked, %d failure(s)" % (n, len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
