import base64, os, pathlib, subprocess, sys, re, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN_FILE="/home/sandbox/.vault/github-pat-akl-el-naharda-5c48ce/password"
if not os.path.exists(TOKEN_FILE):
    sys.exit("vault file not visible in this box")

# What the fixers below would change, printed and recorded before they run. A tree that needs a
# fixer run is telling us something - a commit bypassed the pipeline or a tool never ran - so the
# report never fails the publish. It is the record; the gate after the fixers is the decision.
# The fixer chain is a dependency order, not a preference, so it is a list the code checks before it
# runs anything (order_problems below). Two steps take --write explicitly: the rest print what they
# would change and write nothing without it, and a silent no-op here is a publish that looks clean.
FIXERS = [
    ("restnote.py", ["--write"]),
    ("meal_tags.py", []),
    ("hubsync.py", []),
    ("fix_numerals.py", []),
    ("fix_alias_recipe.py", []),
    ("fix_section.py", []),
    ("fix_breadcrumb.py", []),
    ("fix_keywords_section.py", []),
    ("fix_keywords.py", []),
    ("fix_twitter.py", []),
    ("planlist.py", []),
    ("fix_ingsub.py", []),
    ("homefix.py", []),
    ("analytics.py", []),
    ("cardtime.py", ["--write"]),
    ("sitemaplastmod.py", ["--write"]),
    ("fix_plurals.py", []),
    ("deploy_docs.py", []),
]

# every step that writes a page, for the date-stamp edge below
PAGE_WRITERS = [n for n, _ in FIXERS
                if n not in ("restnote.py", "sitemaplastmod.py", "fix_plurals.py", "deploy_docs.py")]


def order_problems(order):
    """The edges nothing else enforces. A reorder that breaks one stops the publish before it runs.

    restnote writes the rest line the cards read: hubsync rebuilds the hub and search cards from it,
    cardtime measures the card's time against it, relate copies it into the related cards. Run it
    after any of them and the cards are built without the rest crest.
    sitemaplastmod stamps each page's date from what the page writers changed, so it runs after them.
    fix_plurals is the last writer: any page writer after it can put «12 أفراد» back into the pages,
    and the mirror then carries it.
    """
    pos = {name: i for i, name in enumerate(order)}
    out = []

    def before(a, b, why):
        if a in pos and b in pos and pos[a] >= pos[b]:
            out.append("%s must run before %s (%s)" % (a, b, why))

    before("restnote.py", "hubsync.py", "the hub and search cards are built from the rest line it writes")
    for reader in ("cardtime.py", "searchcards.py", "relate.py"):
        before("restnote.py", reader, "the cards read the rest line it writes")
    for writer in PAGE_WRITERS:
        before(writer, "sitemaplastmod.py", "sitemaplastmod stamps the dates from what the writers changed")
    if order[-2:] != ["fix_plurals.py", "deploy_docs.py"]:
        out.append("fix_plurals.py must be the last writer before deploy_docs.py "
                   "(a writer after it puts «12 أفراد» back and the mirror carries it)")
    return out


DRIFT_CHECKS = [
    ("cardtime.py", "--check"),
    ("planlist.py", "--check"),
    ("searchcards.py", "--check"),
    ("ingsync.py", "--check"),
    ("tipsync.py", "--check"),
    ("syncdata_from_pages.py", "--check"),
    ("slimcatalog.py", "--check"),
    ("sitemaplastmod.py", "--check"),
    ("deploy_docs.py", "--check"),
]


def drift_report():
    lines = ["publish drift report %s" % time.strftime("%Y-%m-%d %H:%M:%S")]
    for tool, arg in DRIFT_CHECKS:
        r = subprocess.run([sys.executable, str(ROOT / "tools" / tool), arg],
                           capture_output=True, text=True, cwd=str(ROOT))
        out = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        if r.returncode == 0:
            lines.append("  %-26s clean   %s" % (tool, out[-1] if out else ""))
        else:
            detail = [l for l in out if l.startswith("FAIL")] or out[-3:]
            lines.append("  %-26s DRIFT   %s" % (tool, detail[0] if detail else ""))
            for d in detail[1:4]:
                lines.append("  %-26s         %s" % ("", d))
    print("drift before the fixers:")
    print("\n".join(lines[1:]))
    try:
        with (ROOT / ".git" / "publish-drift.log").open("a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n\n")
    except OSError as e:
        print("drift report: could not be recorded (%s)" % e)

repo = str(ROOT)


def run(args, **kw):
    """git and the tools, run in the tree, with the output captured."""
    return subprocess.run(args, cwd=repo, capture_output=True, text=True, **kw)


def date_commit():
    """The dates belong to the commit that moved them, so they are stamped after it lands.

    Each page's date comes from the commit that last changed its content. Stamping before the commit
    publishes the previous commit's date - the lag the reviewer found on balonat-batatis and
    makserat-siniya-moqarmesha - and it would hand them the same finding every night. So the main
    commit is made and pushed first, then sitemaplastmod --write runs against the history that now
    includes it, and anything it moves becomes a second small commit that touches only the dates and
    the mirror. The gate judges that commit before it is pushed.
    """
    st = subprocess.run([sys.executable, str(ROOT / "tools" / "sitemaplastmod.py"), "--write"],
                        capture_output=True, text=True, cwd=str(ROOT))
    print(st.stdout.strip() or st.stderr.strip()[-300:])
    if st.returncode != 0:
        sys.exit("sitemaplastmod FAILED after the commit, the dates are not stamped")
    dirty = run(["git", "status", "--porcelain"]).stdout.strip()
    if not dirty:
        print("dates: nothing to stamp, the committed pages already match their history")
        return True
    dd = subprocess.run([sys.executable, str(ROOT / "tools" / "deploy_docs.py")],
                        capture_output=True, text=True, cwd=str(ROOT))
    print(dd.stdout.strip().splitlines()[-1] if dd.stdout.strip() else dd.stderr[-200:])
    if dd.returncode != 0:
        sys.exit("deploy_docs FAILED after stamping the dates, nothing pushed")
    first = run(["git", "rev-parse", "--short", "HEAD"]).stdout.strip()
    print("dates:", dirty.replace("\n", " | ")[:400])
    run(["git", "add", "-A"])
    r = run(["git", "commit", "-m",
             "dates: lastmod and page dates from the history that includes %s" % first])
    print("commit:", r.returncode, r.stdout[-300:], r.stderr[-300:])
    if r.returncode != 0:
        sys.exit("the dates commit FAILED, nothing pushed")
    g = subprocess.run([sys.executable, str(ROOT / "tools" / "gate.py")], capture_output=True, text=True)
    print(g.stdout.strip()[-1200:])
    if g.returncode != 0:
        sys.exit("gate FAILED on the dates commit, nothing pushed")
    sys.path.insert(0, str(ROOT / "tools"))
    import pushflow
    return pushflow.push_checked(str(ROOT), checks_ok=True) == 0



if __name__ == "__main__":
    _problems = order_problems([name for name, _ in FIXERS])
    if _problems:
        sys.exit("publish: the fixer order breaks a dependency, nothing pushed:\n  " + "\n  ".join(_problems))

    drift_report()
    # one cache key per asset across every page, computed from the asset's own bytes
    st = subprocess.run([sys.executable, str(ROOT / "tools/stamp_assets.py")], capture_output=True, text=True, cwd=str(ROOT))
    print(st.stdout.strip() or st.stderr.strip()[-300:])
    if st.returncode != 0:
        sys.exit("stamp FAILED, nothing pushed")

    # the search page's static cards are generated, so regenerate them before the gate
    pr=subprocess.run(["node",str(ROOT/"prerender_search.js")],capture_output=True,text=True,cwd=str(ROOT))
    print(pr.stdout.strip() or pr.stderr.strip()[-300:])
    if pr.returncode!=0:
        sys.exit("prerender FAILED, nothing pushed")
    # hub cards, counters and ItemList are rebuilt from data.js; hubsync writes «N دقيقة» back into the
    # cards, so the plural pass has to run after it, not before
    tt = subprocess.run(["node", str(ROOT / "tools/test_plan_allocate.js")], capture_output=True, text=True, cwd=str(ROOT))
    print(tt.stdout.strip().splitlines()[-1] if tt.stdout.strip() else tt.stderr[-200:])
    if tt.returncode != 0:
        sys.exit("plan-allocate tests FAILED, nothing pushed")
    for step, extra in FIXERS:
        r2 = subprocess.run([sys.executable, str(ROOT / "tools" / step)] + extra, capture_output=True, text=True, cwd=str(ROOT))
        print(r2.stdout.strip() or r2.stderr.strip()[-200:])
        if r2.returncode != 0:
            sys.exit("%s FAILED, nothing pushed" % step)

    # the publishing mirror must be byte-identical to the tree, or Pages would serve something stale
    # data.js يتبع الصفحات دايمًا: المولّد بيزامن النصوص قبل أي فحص، والبوابة بترفض أي انحراف بعده
    ig = subprocess.run([sys.executable, str(ROOT / "tools/ingsync.py"), "--write"], capture_output=True, text=True, cwd=str(ROOT))
    ts = subprocess.run([sys.executable, str(ROOT / "tools/tipsync.py"), "--write"], capture_output=True, text=True, cwd=str(ROOT))
    sd = subprocess.run([sys.executable, str(ROOT / "tools/syncdata_from_pages.py"), "--write"], capture_output=True, text=True, cwd=str(ROOT))
    print(sd.stdout.strip().splitlines()[-1] if sd.stdout.strip() else sd.stderr[-200:])
    if sd.returncode != 0:
        sys.exit("data.js could not be synced from the pages, nothing pushed")

    # data.js بيتغيّر لحد هنا (cardtime وmetacheck وsyncdata بيكتبوا فيه)، والتوكن لازم يطابق
    # الملف النهائي، فبنعيد الختم بعد ما البيانات تستقر — الختم بيكتب ?v= من md5 الملف نفسه.
    st2 = subprocess.run([sys.executable, str(ROOT / "tools/stamp_assets.py")], capture_output=True, text=True, cwd=str(ROOT))
    print(st2.stdout.strip() or st2.stderr.strip()[-200:])
    if st2.returncode != 0:
        sys.exit("stamp (after data.js settled) FAILED, nothing pushed")
    dc = subprocess.run([sys.executable, str(ROOT / "tools/deploy_docs.py"), "--check"], capture_output=True, text=True, cwd=str(ROOT))
    print(dc.stdout.strip().splitlines()[-1] if dc.stdout.strip() else dc.stderr[-200:])
    if dc.returncode != 0:
        sys.exit("docs mirror is stale, nothing pushed")

    # the gate runs after the fixers, never before them: they are idempotent normalisers over
    # generated output, so a tree that is merely behind is brought up to date and then judged.
    # What the gate still stops is everything the fixers cannot repair.
    # pre-publish gate: links, pages, sitemap and json-ld must all resolve before anything is pushed
    g=subprocess.run([sys.executable,str(ROOT/"tools/gate.py")],capture_output=True,text=True)
    print(g.stdout.strip())
    if g.returncode!=0:
        sys.exit("gate FAILED locally, nothing pushed")

    # the page-level gate: canonical/og:url/og:image per page, directory links, menu sections
    pf=subprocess.run([sys.executable,str(ROOT/"preflight.py")],capture_output=True,text=True,cwd=str(ROOT))
    print(pf.stdout.strip())
    if pf.returncode!=0:
        sys.exit("preflight FAILED, nothing pushed")
    # every card bullet must belong to its own dish (guide.py rules, checked page by page)
    cc=subprocess.run([sys.executable,str(ROOT/"tools/cardcheck.py")],capture_output=True,text=True)
    print(cc.stdout.strip())
    if cc.returncode!=0:
        sys.exit("card check FAILED, nothing pushed")
    # every recorded source must resolve and name the dish it is cited for
    sc=subprocess.run([sys.executable,str(ROOT/"tools/srccheck.py")],capture_output=True,text=True)
    print(sc.stdout.strip())
    if sc.returncode!=0:
        sys.exit("source check FAILED, nothing pushed")
    print("previous author:", run(["git","log","-1","--format=%an <%ae>"]).stdout.strip())
    run(["git","config","user.name","anabosha1998-cloud"])
    run(["git","config","user.email","anabosha1998-cloud@users.noreply.github.com"])
    msg=sys.argv[1] if len(sys.argv)>1 else "update"
    r=run(["git","add","-A"]); print("add:", r.returncode, r.stderr[-300:])
    r=run(["git","commit","-m",msg]); print("commit:", r.returncode, r.stdout[-300:], r.stderr[-300:])
    # every check above exits on failure, so reaching this line means the gate passed. push_checked takes
    # that as a fact it must not assume: it refuses to push when it is told the gate did not pass, and it
    # posts the status for this commit before main is touched, never after.
    sys.path.insert(0, str(ROOT / "tools"))
    import pushflow
    pushed = pushflow.push_checked(str(ROOT), checks_ok=True) == 0
    if pushed:
        # the dates are stamped from the history that now includes the commit we just pushed
        pushed = date_commit()
    print("head:", run(["git","log","-1","--format=%H %s"]).stdout.strip())
    # post-deploy gate: every sitemap url and hub page must answer 200 from the live site
    if pushed:
        for attempt in range(4):
            time.sleep(20)
            g=subprocess.run([sys.executable,str(ROOT/"tools/gate.py"),"--live"],capture_output=True,text=True)
            if g.returncode==0:
                print(g.stdout.strip()); break
            print("live gate attempt %d:" % (attempt+1), g.stdout.strip()[-600:])
        else:
            sys.exit("live gate FAILED after deploy, pages are not all serving 200")
        # prove the live pages serve this commit's bytes, not a stale copy
        for attempt in range(5):
            sc=subprocess.run([sys.executable,str(ROOT/"tools/servecheck.py"),"--range","HEAD~1..HEAD"],capture_output=True,text=True)
            print("servecheck attempt %d:" % (attempt+1), sc.stdout.strip()[-700:])
            if sc.returncode==0: break
            time.sleep(20)
        else:
            sys.exit("servecheck FAILED: live pages do not serve this commit's bytes")
