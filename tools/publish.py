import base64, os, pathlib, subprocess, sys, re, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN_FILE="/home/sandbox/.vault/github-pat-akl-el-naharda-5c48ce/password"
if not os.path.exists(TOKEN_FILE):
    sys.exit("vault file not visible in this box")

# What the fixers below would change, printed and recorded before they run. A tree that needs a
# fixer run is telling us something - a commit bypassed the pipeline or a tool never ran - so the
# report never fails the publish. It is the record; the gate after the fixers is the decision.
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
for step in ("meal_tags.py", "hubsync.py", "fix_plurals.py", "fix_numerals.py", "fix_alias_recipe.py", "fix_section.py", "fix_breadcrumb.py", "fix_keywords_section.py", "fix_keywords.py", "fix_twitter.py", "planlist.py", "fix_ingsub.py", "homefix.py", "analytics.py", "sitemaplastmod.py", "deploy_docs.py"):
    extra = ["--write"] if step == "sitemaplastmod.py" else []   # the other steps write by default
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
repo=str(ROOT)
def run(args, **kw):
    return subprocess.run(args, cwd=repo, capture_output=True, text=True, **kw)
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
