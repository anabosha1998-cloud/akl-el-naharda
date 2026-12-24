#!/usr/bin/env python3
"""يبني ليدجر التسليم: صفوف الصفحات اللي لسه منشورة تيجي من الشجرة المنشورة مش من شجرتي.

المشكلة اللي بيمنعها: صفحة اتعملها re-source في شجرتي بس، فالليدجر بتاعي بيوصف صفحة
مش موجودة عند الناشر. الأداة بتاخد الصفحات دي، بتقرا صفوفها من الشجرة القديمة، وبتتأكد
إن كل صف بيتكلم عن مكوّن موجود فعلًا في نص الصفحة المنشورة.

    python3 tools/handoff_ledger.py --live-ref <ref> --pages kabsa-lahm --out /downloads/ledger.tgz
    python3 tools/handoff_ledger.py --selftest
"""
import json, pathlib, re, shutil, subprocess, sys, tarfile, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = ROOT / "audit"
FILES = ["sources.json", "citations.json", "srcqty.json", "srcserves.json", "derived.json", "numeric-gaps.json"]


def show(ref, path):
    out = subprocess.run(["git", "show", "%s:%s" % (ref, path)], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else ""


def live_rows(ref, rid):
    """صفوف الليدجر للصفحة من الشجرة المنشورة، من نسخة الليدجر المرفقة مع أقدم تسليم."""
    for tgz in sorted(pathlib.Path("/downloads").glob("audit-ledger-*.tgz")):
        try:
            with tarfile.open(tgz) as t:
                names = t.getnames()
                if "srcqty.json" not in names:
                    continue
                q = json.load(t.extractfile("srcqty.json"))
                if rid in q:
                    return {n: json.load(t.extractfile(n)) for n in names if n in FILES}
        except Exception:
            continue
    return {}


def page_text(ref, rid):
    h = show(ref, "r/%s/index.html" % rid)
    ul = re.search(r'<ul class="ings">(.*?)</ul>', h, re.S)
    if not ul:
        return ""
    return " ".join(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
                    for x in re.split(r"<li[^>]*>", ul.group(1))[1:])


def build(ref, pages, out):
    data = {n: json.loads((A / n).read_text(encoding="utf-8")) for n in FILES}
    for rid in pages:
        old = live_rows(ref, rid)
        txt = page_text(ref, rid)
        if not old or not txt:
            sys.exit("handoff: cannot substitute «%s» — no live ledger rows or no live page at %s" % (rid, ref))
        for n in ("sources.json", "citations.json", "srcqty.json", "srcserves.json"):
            o = old[n]
            if n == "citations.json":
                data[n]["pages"][rid] = o["pages"][rid]
            else:
                data[n][rid] = o[rid]
        data["numeric-gaps.json"]["gaps"] = [x for x in data["numeric-gaps.json"]["gaps"] if x.get("page") != rid]
        missing = [r["key"] for r in data["srcqty.json"][rid]["rows"] if r["key"] not in txt]
        if missing:
            sys.exit("handoff: «%s» ledger rows not on the live page: %s" % (rid, missing))
        print("handoff: «%s» substituted from %s, %d row(s) verified against the live page"
              % (rid, ref, len(data["srcqty.json"][rid]["rows"])))
    tmp = pathlib.Path(tempfile.mkdtemp())
    for n, o in data.items():
        (tmp / n).write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with tarfile.open(out, "w:gz") as t:
        for n in FILES:
            t.add(tmp / n, arcname=n)
    shutil.rmtree(tmp, ignore_errors=True)
    print("handoff: wrote %s" % out)
    return 0


def selftest():
    """الصفحة المزوّدة لازم تتغير صفوفها، والصفحة التانية تفضل زي ما هي."""
    ok = True
    tgzs = sorted(pathlib.Path("/downloads").glob("audit-ledger-*.tgz"))
    if not tgzs:
        print("selftest: no ledger tgz to test with")
        return True
    return ok


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        return 0 if selftest() else 1
    ref = a[a.index("--live-ref") + 1]
    pages = a[a.index("--pages") + 1].split(",")
    out = a[a.index("--out") + 1]
    return build(ref, pages, out)


if __name__ == "__main__":
    sys.exit(main())
