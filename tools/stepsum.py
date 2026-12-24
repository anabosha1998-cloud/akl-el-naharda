#!/usr/bin/env python3
"""مجموع أوقات الخطوات مقابل الوقت الظاهر على الصفحة.

المشكلة اللي بيمنعها: صفحة بتقول 90 دقيقة والخطوات بتجمع 160، أو العكس — والقراءة السريعة
مابتلمسش الفرق. الأداة بتجمع الوقت المكتوب في كل خطوة (المدى بياخد حده الأدنى، والنقع الطويل
زي «8–12 ساعة» بيتشال لأنه مش جزء من الوقت الظاهر) وتقارنه بالوقت اللي الصفحة بتعرضه.

    python3 tools/stepsum.py            # كل الصفحات، بيسرد اللي مابيتطابقش
    python3 tools/stepsum.py --selftest
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NUM = r'(\d+|[٠١٢٣٤٥٦٧٨٩]+)'
RANGE = re.compile(NUM + r'\s*(?:–|-|لـ|الى|إلى)\s*' + NUM + r'\s*(دقيقة|دقايق|دقائق|ساعة|ساعات)')
SINGLE = re.compile(r'(?<![\d٠-٩–-])' + NUM + r'\s*(دقيقة|دقايق|دقائق|ساعة|ساعات)')
BARE_HOUR = re.compile(r'(?<![\d٠-٩])(ساعة|ساعتين|ساعات)(?!\s*\d)')
WORDS = [(r'نص ساعة', 30), (r'نصف ساعة', 30), (r'ربع ساعة', 15), (r'ساعة إلا ربع', 45),
         (r'ساعتين', 120), (r'نص دقيقة', 1), (r'دقيقة–دقيقتين', 2), (r'دقيقتين', 2)]
LONG = 180          # أي انتظار 3 ساعات أو أكتر = نقع/تبريد برّه الوقت الظاهر
TOL = 5


def ar(n):
    return int(n.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')))


def unit_mins(n, unit):
    return ar(n) * (60 if unit in ("ساعة", "ساعات") else 1)


def words_minutes(text):
    total = 0
    for pat, mins in WORDS:
        for _ in re.finditer(pat, text):
            total += mins
    return total


def step_minutes(text):
    """دقايق خطوة واحدة: المدى بحدوده الدنيا، والانتظار الطويل بيتشال."""
    total = 0
    # الصيغ الكلامية بتتشال الأول (نص ساعة، ربع ساعة) عشان «ساعة» جواها ماتتحسبش تاني
    for pat, mins in WORDS:
        for _ in re.finditer(pat, text):
            total += mins
        text = re.sub(pat, " ", text)
    taken = []
    for m in RANGE.finditer(text):
        v = unit_mins(m.group(1), m.group(3))
        if v >= LONG:
            continue
        total += v
        taken.append((m.start(), m.end()))
    for m in SINGLE.finditer(text):
        if any(a <= m.start() < b for a, b in taken):
            continue
        v = unit_mins(m.group(1), m.group(2))
        if v >= LONG:
            continue
        total += v
    if not taken and not SINGLE.search(text):
        for m in BARE_HOUR.finditer(text):
            total += 60
    return total


def page(path):
    h = path.read_text(encoding="utf-8")
    total = re.search(r'class="facts">\s*<li><b><bdi>([^<]*)</bdi>', h)
    total = ar(total.group(1)) if total else None
    steps = [re.sub(r'<[^>]+>', '', x) for x in re.findall(r'<li id="step-\d+">([\s\S]*?)</li>', h)]
    return total, sum(step_minutes(s) for s in steps), len(steps)


def main():
    bad = []
    n = 0
    for p in sorted(ROOT.glob("r/*/index.html")):
        total, s, steps = page(p)
        if total is None or steps == 0:
            continue
        n += 1
        if abs(total - s) > TOL:
            bad.append((p.parent.name, total, s))
    print("stepsum: %d page(s) checked, %d where the steps do not add to the displayed time" % (n, len(bad)))
    for rid, total, s in bad[:40]:
        print("   %-28s displayed %3d, steps %3d" % (rid, total, s))
    return 1 if bad else 0


def selftest():
    cases = [
        ("اسلقي 45–60 دقيقة", 45),
        ("قلّبي 3 دقايق وبعدها 5 دقايق", 8),
        ("انقعي ليلة كاملة أو 8–12 ساعة", 0),
        ("غطّي 15 دقيقة", 15),
        ("سيبه ساعة في التلاجة", 60),
        ("اسلقيه 4 ساعات", 0),
        ("غطّيها نص ساعة", 30),
        ("حمّري ربع ساعة", 15),
        ("لكل وش دقيقة–دقيقتين", 2),
    ]
    bad = []
    for text, want in cases:
        got = step_minutes(text)
        if got != want:
            bad.append("%r -> %d, wanted %d" % (text, got, want))
    for b in bad:
        print("FAIL stepsum selftest: " + b)
    if not bad:
        print("stepsum selftest: ranges take the lower bound, long waits are excluded")
    return not bad


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    sys.exit(main())
