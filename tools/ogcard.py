#!/usr/bin/env python3
"""يولّد كروت الشير (assets/og/<id>.jpg) من assets/data.js على نفس قالب الكروت المنشورة."""
import argparse, json, os, pathlib
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = os.environ.get("OGCARD_FONT", "/workspace/fonts/NotoSansArabic.ttf")
W, H = 1200, 630
BG      = (255, 247, 236)
DEEP    = (146, 55, 36)
DONUT   = (216, 67, 43)
RULE    = (250, 218, 207)
INK     = (43, 33, 24)
GREY    = (102, 89, 73)
WHITE   = (255, 247, 236)
TAGLINE = "اكل بيتي، مقادير مظبوطة"

def serve_txt(serves):
    """«6 أفراد» للعدد، أو نص المصدر زي «8 أرغفة» — نفس قاعدة gen.py."""
    return "%d أفراد" % serves if isinstance(serves, int) else str(serves)

def font(weight, size):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_axes([weight, 100])
    except Exception: pass
    return f

def _ink(im):
    m = np.asarray(im) > 40
    ys, xs = np.nonzero(m)
    if len(xs) == 0: return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1

def fit(text, weight, size, max_w=None):
    """حجم ثابت متعاير على الكروت المنشورة، ويقلّ بس لو النص أعرض من max_w."""
    if not max_w:
        return size
    im = Image.new("L", (4000, 900), 0)
    ImageDraw.Draw(im).text((3800, 700), text, font=font(weight, size), fill=255, anchor="rs")
    bb = _ink(im); w = bb[2] - bb[0]
    floor = int(round(size * 0.5))
    return size if w <= max_w else max(floor, int(size * max_w / w))

def text_at(img, text, weight, size, right, baseline, color, max_w=None):
    size = fit(text, weight, size, max_w)
    ImageDraw.Draw(img).text((right, baseline), text, font=font(weight, size), fill=color, anchor="rs")
    return size

def recipe_card(rec, path):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 34, 331, 93], radius=29, outline=DEEP, width=2)
    text_at(img, TAGLINE, 800, 24, 320, 78, DEEP, max_w=272)
    d.ellipse([1052, 36, 1112, 96], fill=DONUT)
    d.ellipse([1070, 54, 1094, 78], fill=BG)
    text_at(img, rec.get("brand", "حلة وملح"), 800, 29, 1028, 96, DEEP, max_w=190)
    d.rectangle([36, 140, 1165, 151], fill=RULE)
    text_at(img, rec["t"], 900, 95, 1116, 322, INK, max_w=1040)
    text_at(img, "%s دقيقة، %s" % (rec["time"], serve_txt(rec["serves"])), 500, 37, 1116, 391, GREY, max_w=1040)
    col = rec.get("color") or "#D8432B"
    col = tuple(int(col[i:i+2], 16) for i in (1, 3, 5))
    size = fit(rec["cname"], 900, 27)
    tw = ImageDraw.Draw(img).textlength(rec["cname"], font=font(800, size))
    pw = max(165, int(tw) + 28)
    d.rounded_rectangle([1117 - pw, 440, 1117, 497], radius=10, fill=col)
    ImageDraw.Draw(img).text((1117 - pw / 2, 470), rec["cname"], font=font(900, size), fill=WHITE, anchor="mm")
    img.save(path, "JPEG", quality=80, subsampling=2, optimize=True)
    return path


def home_card(path, count=501):
    """كارت الرئيسية: نفس قالب كروت الوصفات، بعنوان الاسم الجديد وعدد الوصفات الصح."""
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.ellipse([150 - 280, 500 - 280, 150 + 280, 500 + 280], fill=(251, 223, 211))
    d.rounded_rectangle([80, 70, 471, 144], radius=37, outline=DEEP, width=2)
    text_at(img, "اكل بيتي · مقادير مظبوطة", 800, 34, 447, 122, DEEP, max_w=330)
    d.ellipse([1052, 174, 1112, 234], fill=DONUT)
    d.ellipse([1070, 192, 1094, 216], fill=BG)
    text_at(img, "حلة وملح", 800, 40, 1028, 234, DEEP, max_w=200)
    text_at(img, "حلة وملح", 900, 120, 1116, 352, INK, max_w=1040)
    text_at(img, "%d وصفة بيتي · بدائل للمكوّنات · وعندي إيه يقولك تطبخي إيه" % count,
            500, 44, 1117, 452, GREY, max_w=1000)
    img.save(path, "JPEG", quality=80, subsampling=2, optimize=True)
    return path

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--out", default="")
    ap.add_argument("--brand", default="حلة وملح")
    ap.add_argument("--home", action="store_true")
    a = ap.parse_args()
    src = (ROOT / "assets" / "data.js").read_text(encoding="utf-8")
    recs, _ = json.JSONDecoder().raw_decode(src, src.index("["))
    out = pathlib.Path(a.out) if a.out else ROOT / "assets" / "og"
    out.mkdir(parents=True, exist_ok=True)
    if a.home:
        home_card(out / "og.jpg"); home_card(ROOT / "assets" / "img" / "og.jpg")
        print("home card written"); return
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    n = 0
    for r in recs:
        r["brand"] = a.brand
        if only and r["id"] not in only: continue
        recipe_card(r, out / ("%s.jpg" % r["id"])); n += 1
    print("cards: %d -> %s" % (n, out))

if __name__ == "__main__":
    main()
