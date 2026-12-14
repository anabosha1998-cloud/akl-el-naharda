#!/usr/bin/env python3
"""Prove the checked-push flow on a scratch branch, without touching main.

    python3 tools/test_pushflow.py

It protects a throwaway branch with the same required status check main will carry, then shows four
things and prints the server's own responses:

  A. a commit pushed to the protected branch with no status is REFUSED by the server
  B. the same commit through tools/pushflow.py is ACCEPTED, because the status is posted first
  C. told the gate did not pass, pushflow refuses and the branch does not move
  D. when the status post fails (bad token), pushflow stops before the branch is touched

It deletes the protection and both branches at the end. main is never a target.
"""
import json, pathlib, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pushflow

ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
TARGET = "refs/heads/flowtest/target"
BRANCHES = ("flowtest/target", "flowtest/work")
tok = pushflow.token()
ok = True


def git(*a, tok=tok):
    return pushflow.git(list(a), ROOT, tok)


def say(label, passed, detail=""):
    global ok
    ok = ok and passed
    print("%s %s%s" % ("PASS" if passed else "FAIL", label, ("  |  " + detail) if detail else ""))


def head(ref):
    rc, out = git("ls-remote", pushflow.URL, ref)
    return out.split()[0] if rc == 0 and out else ""


def commit(msg):
    git("checkout", "-q", "-B", "flowtest/work", "main")
    git("commit", "-q", "--allow-empty", "-m", msg)
    rc, out = git("rev-parse", "HEAD")
    return out.split()[0]


try:
    print("== setup: scratch branch from main, protected with required check «%s»" % pushflow.STATUS_CONTEXT)
    git("push", pushflow.URL, "main:" + TARGET)
    code, body = pushflow.api("PUT", "/branches/flowtest/target/protection", tok,
                              {"required_status_checks": {"strict": True, "contexts": [pushflow.STATUS_CONTEXT]},
                               "enforce_admins": True, "required_pull_request_reviews": None, "restrictions": None})
    say("protection on flowtest/target", code == 200, "HTTP %s" % code)

    # A. no status -> refused
    sha_a = commit("flowtest: A, no status")
    rc, out = git("push", pushflow.URL, "%s:%s" % (sha_a, TARGET))
    print("   raw:\n     " + "\n     ".join(out.splitlines()[-4:]))
    say("A. a direct push with no status is refused", rc != 0 and "hook declined" in out)
    say("A. the branch did not move", head(TARGET) != sha_a)

    # B. through pushflow -> accepted
    print("== B. the same commit through tools/pushflow.py")
    rc = pushflow.push_checked(ROOT, checks_ok=True, target=TARGET)
    say("B. push_checked returned 0", rc == 0)
    say("B. the branch now carries that commit", head(TARGET) == sha_a)

    # C. gate did not pass -> nothing pushed
    sha_c = commit("flowtest: C, gate did not pass")
    print("== C. told the gate did not pass")
    rc = pushflow.push_checked(ROOT, checks_ok=False, target=TARGET)
    say("C. push_checked returned 1", rc == 1)
    say("C. the branch did not move", head(TARGET) == sha_a)

    # D. the status post does not come back success -> stop before the push
    sha_d = commit("flowtest: D, the status post fails")
    print("== D. the status post comes back 401")
    real_post = pushflow.post_status
    pushflow.post_status = lambda sha, tok, state, desc: (401, {"error": "bad credentials"})
    try:
        rc = pushflow.push_checked(ROOT, checks_ok=True, target=TARGET)
    finally:
        pushflow.post_status = real_post
    say("D. push_checked returned 1", rc == 1)
    say("D. the branch did not move", head(TARGET) == sha_a)
    say("D. no status was left on the commit", not pushflow.status_of(sha_d, tok).get(pushflow.STATUS_CONTEXT))

    # E. the status posts but does not read back -> stop before the push
    sha_e = commit("flowtest: E, the status does not read back")
    print("== E. the status reads back as something else")
    real_read = pushflow.status_of
    pushflow.status_of = lambda sha, tok: {}
    try:
        rc = pushflow.push_checked(ROOT, checks_ok=True, target=TARGET)
    finally:
        pushflow.status_of = real_read
    say("E. push_checked returned 1", rc == 1)
    say("E. the branch did not move", head(TARGET) == sha_a)

    # F. a bad token cannot even reach the branch, and says so instead of pretending
    print("== F. a bad token")
    commit("flowtest: F, bad token")
    rc = pushflow.push_checked(ROOT, checks_ok=True, target=TARGET, tok="ghp_not_a_real_token_000000000000000000")
    say("F. push_checked returned 1", rc == 1)
    say("F. the branch did not move", head(TARGET) == sha_a)
finally:
    print("== cleanup")
    code, _ = pushflow.api("DELETE", "/branches/flowtest/target/protection", tok)
    print("   protection removed: HTTP %s" % code)
    for b in BRANCHES:
        rc, out = git("push", pushflow.URL, "--delete", b)
        print("   %s deleted: rc=%s" % (b, rc))
    git("checkout", "-q", "main")
    rc, out = git("ls-remote", "--heads", pushflow.URL)
    print("   remote heads now: " + " ".join(sorted(l.split("refs/heads/")[-1] for l in out.splitlines() if "refs/heads/" in l)))

print("\nRESULT:", "ALL PASS" if ok else "SOMETHING FAILED")
sys.exit(0 if ok else 1)
