#!/usr/bin/env python3
"""كل صفحة فيها حشو وفيها كلام فريزر أو تخزين نيء — قايمة للمراجعة بالعين.

القاعدة: الوصفة اللي فيها مكوّن محشو بمكوّن تاني، أي كان القسم، وكلامها عن التخزين
لازم يتقال فيه الحالة (نيء/مطبوخ) ويسنده مصدر ينطبق عليها. الأداة دي مش بتحكم؛
بتطلّع القايمة اللي تتراجع واحد واحد، عشان مفيش مراجعة ٤٨٩ صفحة بالإيد.

    python3 tools/stuffcheck.py            # القايمة
    python3 tools/stuffcheck.py --quiet    # العدد بس
"""
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STUFF = re.compile(r"محشي|محشى|محشو|نحشي|احشي|احشيه|يتحشى")
# طبخ مسبق: تجميد بيطلب منك تسوي/تسلقي/تخبزي الحاجة الأول. ممنوع، وممنوع أكتر للطيور المحشية.
PRECOOK = re.compile(r"(فريزر|تجمّد|تجميد)[^.]{0,60}"
                     r"(قبل ما (?:يتسلق|يستوي|يخبز|يتقلى|يتشوى)|سويها نص سوا|اسلقيه قبل)")
COLD = re.compile(r"فريزر|تجميد|تجمّد|مجمّد|متجمد|نيء|نيّة")


def steps_text(page):
    s = page.read_text(encoding="utf-8")
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", s, flags=re.S)
    m = re.search(r'<ol class="steps">(.*?)</ol>', s, re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1)))) if m else ""


def title_text(page):
    s = page.read_text(encoding="utf-8")
    m = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))) if m else ""


def keep_lines(page):
    s = page.read_text(encoding="utf-8")
    m = re.search(r'<section[^>]*id="keep".*?</section>', s, re.S)
    if not m:
        return []
    out = []
    for li in re.findall(r"<li>(.*?)</li>", m.group(0), re.S):
        t = html.unescape(re.sub(r"<[^>]+>", "", li))
        out.append(re.sub(r"\s+", " ", t).strip())
    return out


def hits():
    out = []
    for page in sorted((ROOT / "r").glob("*/index.html")):
        # الحشو لازم يكون فعل في الخطوات أو في اسم الوصفة — مش كلمة في كارت «جرّبي كمان».
        if not (STUFF.search(steps_text(page)) or STUFF.search(title_text(page))):
            continue
        if not COLD.search(" ".join(keep_lines(page))):
            continue
        out.append((page.parent.name, [x for x in keep_lines(page) if COLD.search(x)]))
    return out


def precook_hits():
    out = []
    for page in sorted((ROOT / "r").glob("*/index.html")):
        for line in keep_lines(page):
            if PRECOOK.search(line):
                out.append((page.parent.name, line))
    return out


def main():
    pre = precook_hits()
    print("pages with pre-cook freezer advice: %d" % len(pre))
    for pid, line in pre:
        print("- %s: %s" % (pid, line))
    rows = hits()
    if "--quiet" in sys.argv:
        print("pages with stuffing and cold-storage copy: %d" % len(rows))
        return 0
    print("pages with stuffing and cold-storage copy: %d" % len(rows))
    for pid, lines in rows:
        print("- %s" % pid)
        for x in lines:
            print("    · %s" % x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
