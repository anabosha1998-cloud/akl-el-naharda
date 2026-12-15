"""Push a checked commit the only way a protected main accepts it.

A commit reaches main only if it already carries a green status from the gate run that just passed.
The order is fixed and it matters:

  1. push the commit to a temporary branch, so the sha exists in the repository
  2. post the gate's status against that sha
  3. only if the post came back success and reads back success, push the same sha to main
  4. delete the temporary branch

Step 2 can never run after step 3: a status that lands after the push would describe a commit that
already went through unchecked. If the main push is refused, the green status is replaced with an
error, because a run that did not land must not leave a green dot behind for someone else to ride.

STATUS_CONTEXT is the name of the required status check in main's branch protection rule. It is
deliberately specific to this repository and this gate, so no other check can satisfy it.
"""
import base64, json, pathlib, re, subprocess, sys, time, urllib.error, urllib.request

STATUS_CONTEXT = "gate/akl-el-naharda"
OWNER_REPO = "anabosha1998-cloud/akl-el-naharda"
URL = "https://github.com/%s.git" % OWNER_REPO
API = "https://api.github.com/repos/%s" % OWNER_REPO
TOKEN_FILE = "/home/sandbox/.vault/github-pat-akl-el-naharda-5c48ce/password"


def token():
    p = pathlib.Path(TOKEN_FILE)
    if not p.exists():
        sys.exit("pushflow: vault file not visible in this box")
    return p.read_text().strip()


def git(args, root, tok):
    hdr = "AUTHORIZATION: basic " + base64.b64encode(("x-access-token:" + tok).encode()).decode()
    r = subprocess.run(["git", "-c", "http.https://github.com/.extraheader=" + hdr] + args,
                       cwd=root, capture_output=True, text=True)
    out = (r.stdout + r.stderr).replace(tok, "***")
    out = re.sub(r"x-access-token:[^\s@]+", "x-access-token:***", out)
    return r.returncode, out.strip()


def api(method, path, tok, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + tok,
                                          "Accept": "application/vnd.github+json",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:400]}


def post_status(sha, tok, state, description):
    return api("POST", "/statuses/" + sha, tok,
               {"state": state, "context": STATUS_CONTEXT, "description": description[:140]})


def status_of(sha, tok):
    code, body = api("GET", "/commits/%s/status" % sha, tok)
    if code != 200:
        return {}
    return {s.get("context"): s.get("state") for s in body.get("statuses", [])}


def push_checked(root, checks_ok, target="refs/heads/main", branch_prefix="publish/", tok=None):
    """0 when the target ref now carries this commit, 1 when it stopped (and why is printed)."""
    if not checks_ok:
        print("pushflow: the gate run did not pass, nothing was pushed")
        return 1
    # data.js يتبع الصفحات: المولّد بيزامن النصوص، وبعدها لو فيه فرق باقي الدفع بيقف
    ig = subprocess.run([sys.executable, str(pathlib.Path(root) / "tools" / "ingsync.py"), "--write"],
                        cwd=root, capture_output=True, text=True)
    print((ig.stdout or ig.stderr).strip().splitlines()[-1] if (ig.stdout or ig.stderr).strip() else "")
    ts = subprocess.run([sys.executable, str(pathlib.Path(root) / "tools" / "tipsync.py"), "--write"],
                        cwd=root, capture_output=True, text=True)
    print((ts.stdout or ts.stderr).strip().splitlines()[-1] if (ts.stdout or ts.stderr).strip() else "")
    sd = subprocess.run([sys.executable, str(pathlib.Path(root) / "tools" / "syncdata_from_pages.py"), "--write"],
                        cwd=root, capture_output=True, text=True)
    print((sd.stdout or sd.stderr).strip().splitlines()[-1] if (sd.stdout or sd.stderr).strip() else "")
    if sd.returncode != 0:
        print("pushflow: data.js could not be synced from the pages, nothing was pushed")
        return 1
    sdc = subprocess.run([sys.executable, str(pathlib.Path(root) / "tools" / "syncdata_from_pages.py"), "--check"],
                         cwd=root, capture_output=True, text=True)
    if sdc.returncode != 0:
        print((sdc.stdout or sdc.stderr).strip()[-400:])
        print("pushflow: data.js still differs from the pages, nothing was pushed")
        return 1
    # the card check runs here, on the push path itself: a commit whose recipe cards do not match
    # their own dish never reaches a branch, whatever script called us
    cc = subprocess.run([sys.executable, str(pathlib.Path(root) / "tools" / "cardcheck.py")],
                        cwd=root, capture_output=True, text=True)
    print((cc.stdout or cc.stderr).strip()[-600:])
    if cc.returncode != 0:
        print("pushflow: card check FAILED, nothing was pushed")
        return 1
    tok = tok or token()
    rc, out = git(["rev-parse", "HEAD"], root, tok)
    if rc:
        print("pushflow: cannot read HEAD: %s" % out[-200:])
        return 1
    sha = out.split()[0]
    branch = branch_prefix + time.strftime("%Y%m%d-%H%M%S")
    rc, out = git(["push", URL, "%s:refs/heads/%s" % (sha, branch)], root, tok)
    print("pushflow: temp branch %s: rc=%s %s" % (branch, rc, out[-300:]))
    if rc:
        print("pushflow: the commit could not be pushed to a branch, main was not touched")
        return 1
    code, body = post_status(sha, tok, "success", "gate, preflight and docs mirror passed")
    print("pushflow: status %s on %s -> HTTP %s %s"
          % (STATUS_CONTEXT, sha[:9], code, json.dumps({k: body.get(k) for k in ("state", "context", "error")}, ensure_ascii=False)))
    if code not in (200, 201) or body.get("state") != "success":
        print("pushflow: the status post did not come back success, so main was not pushed")
        git(["push", URL, "--delete", branch], root, tok)
        return 1
    seen = status_of(sha, tok).get(STATUS_CONTEXT)
    print("pushflow: read back %s = %s" % (STATUS_CONTEXT, seen))
    if seen != "success":
        print("pushflow: the commit does not read back as green, so main was not pushed")
        git(["push", URL, "--delete", branch], root, tok)
        return 1
    rc, out = git(["push", URL, "%s:%s" % (sha, target)], root, tok)
    print("pushflow: %s: rc=%s %s" % (target, rc, out[-400:]))
    if rc:
        post_status(sha, tok, "error", "the push to main was refused, this run did not land")
        print("pushflow: the target push was refused and the status is now error; "
              "temp branch %s is left for inspection" % branch)
        return 1
    rc2, out2 = git(["push", URL, "--delete", branch], root, tok)
    print("pushflow: temp branch %s deleted: rc=%s" % (branch, rc2))
    return 0
