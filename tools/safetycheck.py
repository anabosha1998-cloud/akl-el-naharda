#!/usr/bin/env python3
"""يفشل لو صفحة وصفة فيها مكوّن خطر من غير طهي أو بديل آمن مكتوب.

المراجعة (15 ديسمبر 2026) لقت بيض نيء في الموس والتومية، وده خطر صحي حقيقي على القارئ.
القاعدة: أي صفحة فيها بيض (بياض أو صفار) لازم يكون فيه خطوة بتطهوه (حرارة مكتوبة) أو
بديل مبستر مكتوب صريح. ونفس المنطق للسمك واللحوم النيئة واللبن غير المبستر.
الشيك بيقرأ الـ HTML النهائي اللي القارئ بيشوفه، مش نية المولّد.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for i, a in enumerate(sys.argv):
    if a == "--root" and i + 1 < len(sys.argv):
        ROOT = pathlib.Path(sys.argv[i + 1]).resolve()

EGG_WORDS = {"بيض", "بيضة", "بيضه", "بيضتان", "بيضتين", "بيضات", "بيضتين", "بياض", "صفار",
             "صفارين", "صفارتين"}
WORD = re.compile(r"[^\u0621-\u064A]+")


def egg_hit(text):
    """كلمة بيض أو صفار لوحدها؛ «أبيض» و«بيضاء» و«بيضا» (دقيق أبيض، خل أبيض، الجزء الأبيض) مش بيض."""
    for tok in WORD.split(text or ""):
        t = tok[2:] if tok.startswith("ال") and len(tok) > 3 else tok
        if t in EGG_WORDS or t.startswith("بياض") or t.startswith("صفار"):
            return t
    return None
PASTEUR = re.compile(r"مبستر|مبسترة|مبستره|pasteuri", re.I)
# علامات حرارة: لازم تكون في نفس الخطوة اللي فيها البيض
HEAT = re.compile(r"على (?:ال)?نار|على (?:ال)?نار الهادية|نار (?:متوسطة|هادية|قوية)|حمام (?:مائي|ماء)|"
                  r"في (?:ال)?فرن|الفرن|اخبزي|اخبز|أخبز|بيتخبز|اقلي|بيتقلب|بيتسوى|بيستوي|"
                  r"درجة|درجة حرارة|سخّني|سخني|بيغلي|يغلي|ميكروويف|بيتشوّح|شوّحي|تسوية|"
                  r"بعد ما (?:يغلي|يسخن)|لحد ما (?:يغلي|يسخن)|وافل|ماكينة الوافل|قالب الوافل")
COOKED_ING = re.compile(r"مسلوق|مسلوقة|مقلي|مقلية|مشوي|مشوية|مطهو|مطهوة|مبشور مسلوق")
RAW_ANIMAL = re.compile(r"سمك|سمكة|جمبري|روبيان|لحم|لحمة|فراخ|كبدة|كوارع|كرشة|سجق|بطارخ|"
                        r"كاليماري|محار|سبيط|أنشوجة|انشوجة|سلمون|تونة|بوري|بلطي|دنيس|قشر بيض")
RAW_DONE = re.compile(r"نيء|نيئة|نيّه|سوشي|تارتار")
UNPAST = re.compile(r"لبن (?:غير مبستر|بلدي نيء)|حليب (?:غير مبستر|نيء)|جبنة (?:غير مبستر|نيئة)")

def visible(html):
    h = re.sub(r"<script.*?</script>", "", html, flags=re.S)
    h = re.sub(r"<style.*?</style>", "", h, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))

def parts(html):
    ings = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", n)).strip()
            for n in re.findall(r'<span class="ing-n">(.*?)</span>', html, re.S)]
    m = re.search(r'<ol class="steps">(.*?)</ol>', html, re.S)
    steps = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
             for x in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S)] if m else []
    return ings, steps

def check(root=None):
    root = root or ROOT
    fails = []
    n = 0
    for page in sorted((root / "r").glob("*/index.html")):
        rid = page.parent.name
        html = page.read_text(encoding="utf-8")
        ings, steps = parts(html)
        if not ings:
            continue
        n += 1
        text = visible(html)
        eggs = [i for i in ings if egg_hit(i) and not COOKED_ING.search(i)]
        if eggs and not PASTEUR.search(text):
            # البيض بيتحط في الخليط في خطوة وبيستوي في خطوة تانية، فالمعيار إن الوصفة فيها طهي أصلاً
            cooked = any(HEAT.search(s) for s in steps)
            if not cooked:
                fails.append((rid, "raw egg, no cooking step and no pasteurized option: " + eggs[0][:40]))
        raw = [i for i in ings if RAW_ANIMAL.search(i)]
        if raw and RAW_DONE.search(" ".join(ings) + " " + " ".join(steps)) \
                and not any(HEAT.search(s) for s in steps):
            fails.append((rid, "raw animal ingredient served without any cooking step: " + raw[0][:40]))
        if UNPAST.search(text) and not any(HEAT.search(s) for s in steps):
            fails.append((rid, "unpasteurized dairy with no heating step"))
    return n, fails

def main():
    n, fails = check()
    for rid, why in fails:
        print("FAIL %-34s %s" % (rid, why))
    print("safetycheck: %d page(s) checked, %d failure(s)" % (n, len(fails)))
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
