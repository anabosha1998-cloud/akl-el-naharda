#!/usr/bin/env python3
"""Share card (og:image) for one recipe or section, rendered from data.js.

The site's share images are typographic cards, not photographs: cream ground, the site's
logo and tagline at the top, the dish name large, time and servings beneath it, and a
cuisine chip in the section's colour. This rebuilds them from the same data the page uses,
so a card can never disagree with its page.

    python3 tools/ogcard.py machboos-dajaj        # one recipe -> assets/og/machboos-dajaj.jpg
    python3 tools/ogcard.py --all                 # every recipe in data.js
    python3 tools/ogcard.py --section emirati "أكل إماراتي" "#0F766E"

Rendering is HTML through headless Chrome (Arabic shaping needs a real text engine),
then PNG -> JPG at 1200x630.
"""
import json, pathlib, re, subprocess, sys, tempfile, shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "og"
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
FONT = '"Noto Sans Arabic", "Noto Naskh Arabic", system-ui, sans-serif'

HTML = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>
  @page {{ margin:0 }}
  html,body {{ margin:0; padding:0; width:1200px; height:630px; overflow:hidden;
              background:#FFF7EC; font-family:{font}; }}
  .wrap {{ position:relative; width:1200px; height:630px; }}
  .head {{ position:absolute; top:34px; left:34px; right:34px; height:70px; }}
  .tag {{ position:absolute; left:0; top:6px; border:3px solid #D7442B; border-radius:40px;
          padding:6px 22px; color:#D7442B; font-size:24px; font-weight:700; white-space:nowrap; }}
  .brand {{ position:absolute; right:0; top:10px; display:flex; align-items:center; gap:14px; color:#D7442B; white-space:nowrap; }}
  .brand b {{ font-size:27px; font-weight:800; }}
  .dot {{ width:46px; height:46px; border-radius:50%; background:#D7442B;
          display:flex; align-items:center; justify-content:center; }}
  .dot i {{ width:20px; height:20px; border-radius:50%; background:#FFF7EC; }}
  .rule {{ position:absolute; top:132px; left:34px; right:34px; height:12px;
           border-radius:6px; background:#F7D9C8; }}
  .title {{ position:absolute; top:230px; right:80px; left:80px; text-align:right; white-space:nowrap;
            font-size:{tsize}px; font-weight:900; color:#2B2118; line-height:1.1; }}
  .meta {{ position:absolute; top:392px; right:80px; left:80px; text-align:right;
           font-size:30px; font-weight:600; color:#8A7B6C; white-space:nowrap; }}
  .chip {{ position:absolute; top:452px; right:80px; background:{color}; color:#FFF7EC;
           border-radius:16px; padding:12px 30px; font-size:28px; font-weight:800; }}
</style></head><body><div class="wrap">
  <div class="head">
    <div class="tag">اكل بيتي، مقادير مظبوطة</div>
    <div class="brand"><span class="dot"><i></i></span><b>ناكل إيه النهاردة</b></div>
  </div>
  <div class="rule"></div>
  <div class="title">{title}</div>
  <div class="meta">{meta}</div>
  {chip}
</div></body></html>"""


def render(html, out_png):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "card.html"
        p.write_text(html, encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
                        "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=1200,630", "--screenshot=%s" % out_png,
                        p.as_uri()], check=True, capture_output=True)
    from PIL import Image
    im = Image.open(out_png).convert("RGB")
    im = im.resize((1200, 630), Image.LANCZOS)
    jpg = str(out_png).replace(".png", ".jpg")
    im.save(jpg, "JPEG", quality=86, optimize=True)
    return pathlib.Path(jpg)


def card(rec, outdir=OUT):
    outdir.mkdir(parents=True, exist_ok=True)
    title = rec["t"]
    tsize = max(54, min(96, int(1040 / (0.54 * max(1, len(title))))))
    meta = "%s، %s" % (rec.get("ctime") or ("%d دقيقة" % rec["time"]), serves_txt(rec["serves"]))
    chip = '<div class="chip">%s</div>' % rec["cname"] if rec.get("cname") else ""
    html = HTML.format(font=FONT, tsize=tsize, title=title, meta=meta, chip=chip,
                       color=rec.get("color", "#D7442B"))
    png = outdir / ("%s.png" % rec["id"])
    return render(html, png)


def serves_txt(n):
    if isinstance(n, str):
        return n
    return "فردين" if n == 2 else "%d أفراد" % n


def section(slug, title, color, meta="", outdir=OUT):
    outdir.mkdir(parents=True, exist_ok=True)
    rec = {"id": slug, "t": title, "cname": title.split()[-1] if False else "", "color": color}
    html = HTML.format(font=FONT, tsize=max(54, min(96, int(1040 / (0.54 * max(1, len(title)))))),
                       title=title, meta=meta, chip="", color=color)
    png = outdir / ("%s.png" % slug)
    return render(html, png)


if __name__ == "__main__":
    raw = (ROOT / "assets" / "data.js").read_text(encoding="utf-8")
    recs, _ = json.JSONDecoder().raw_decode(raw[raw.index("["):])
    by = {r["id"]: r for r in recs}
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--all":
        for r in recs:
            print(card(r))
    elif args[0] == "--section":
        print(section(args[1], args[2], args[3]))
    else:
        for rid in args:
            print(card(by[rid]))
