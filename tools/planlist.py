#!/usr/bin/env python3
"""The planner's suggestion list comes from data.js, never from a hand-kept list.

The datalist in /planner/ is the only place a dish name can be picked from. It used to be 90
hand-written options against 241 recipes, so most of the catalogue could not be picked and some
options named dishes that do not exist. This rewrites the datalist from the live recipe titles on
every publish.

    python3 tools/planlist.py [--dry-run]   # write the datalist from data.js
    python3 tools/planlist.py --check       # fail if the datalist is behind data.js
    python3 tools/planlist.py --selftest    # plant a moved anchor and a short list
"""
import html, json, pathlib, re, shutil, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "planner/index.html"
DATA = ROOT / "assets/data.js"
ANCHOR = re.compile(r'<datalist id="recipeNames">.*?</datalist>', re.S)
OPTION = re.compile(r'<option value="([^"]*)"')

def titles():
    txt = DATA.read_text(encoding="utf-8")
    start = txt.index("[", txt.index("window.RECIPES"))
    arr, _ = json.JSONDecoder().raw_decode(txt[start:])
    out = []
    for r in arr:
        t = (r.get("t") or "").strip()
        if t and t not in out:
            out.append(t)
    return out

def page_options(text):
    """The option list the planner page actually carries, unescaped, or None when the anchor is gone."""
    m = ANCHOR.search(text)
    if not m:
        return None
    return [html.unescape(v) for v in OPTION.findall(m.group(0))]


def check(page=None):
    """The datalist must carry exactly the live recipe titles in data.js: same set, same count.

    This is the check that was missing while the planner sat 16 dishes behind: nothing counted the
    generated list against its source, so every batch left the planner older than the catalogue.
    """
    page = pathlib.Path(page or PAGE)
    if not page.exists():
        print("FAIL: %s does not exist" % page)
        return 1
    got = page_options(page.read_text(encoding="utf-8"))
    if got is None:
        print('FAIL: the <datalist id="recipeNames"> anchor is not in %s' % page)
        return 1
    want = titles()
    missing = [n for n in want if n not in got]
    extra = [n for n in got if n not in want]
    if missing or extra or len(got) != len(want):
        print("FAIL: planner datalist carries %d option(s) against %d title(s) in data.js"
              % (len(got), len(want)))
        for n in missing[:5]:
            print("FAIL:   no option for %s" % n)
        for n in extra[:5]:
            print("FAIL:   option for %s, not in data.js" % n)
        return 1
    print("planlist: %d option(s) match data.js" % len(got))
    return 0


def apply(page=None, dry=False):
    page = pathlib.Path(page or PAGE)
    names = titles()
    text = page.read_text(encoding="utf-8")
    opts = "".join('<option value="%s">' % html.escape(n, quote=True) for n in names)
    new, n = ANCHOR.subn('<datalist id="recipeNames">' + opts + '</datalist>', text)
    if n != 1:
        # the substitution count used to be thrown away, so a moved anchor printed "(already
        # current)" and exited 0 having written nothing
        print("FAIL: the datalist anchor matched %d time(s) in %s, expected exactly 1 - nothing written"
              % (n, page))
        return 1
    changed = new != text
    if changed and not dry:
        page.write_text(new, encoding="utf-8")
    print("planlist: %d suggestion(s) from data.js%s" % (len(names), "" if changed else " (already current)"))
    return 0


def selftest():
    """Plant both defects in a copy: a moved anchor, and a datalist that is short of data.js."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="planlist-selftest-"))
    try:
        names = titles()
        good = ('<datalist id="recipeNames">'
                + "".join('<option value="%s">' % html.escape(n, quote=True) for n in names)
                + "</datalist>")
        page = tmp / "index.html"
        ok = True
        page.write_text("<html><body>%s</body></html>" % good, encoding="utf-8")
        if apply(page, dry=True) != 0 or check(page) != 0:
            print("selftest FAIL: a current page was reported as a problem")
            ok = False
        opts = good[len('<datalist id="recipeNames">'):-len("</datalist>")]
        moved = tmp / "moved.html"
        moved.write_text('<html><body><datalist id="recipeNamesList">%s</datalist></body></html>' % opts,
                         encoding="utf-8")
        if apply(moved, dry=True) == 0:
            print("selftest FAIL: a moved anchor was reported as already current")
            ok = False
        short = tmp / "short.html"
        short.write_text("<html><body>%s</body></html>"
                         % good.replace('<option value="%s">' % html.escape(names[0], quote=True), "", 1),
                         encoding="utf-8")
        if check(short) == 0:
            print("selftest FAIL: a datalist missing %s passed the count check" % names[0])
            ok = False
        print("selftest:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if "--check" in sys.argv:
        return check()
    return apply(PAGE, dry="--dry-run" in sys.argv)


sys.exit(main())
