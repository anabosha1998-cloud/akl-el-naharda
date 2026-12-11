#!/usr/bin/env python3
"""Prove the live site serves the bytes this commit introduced.

For every page changed in the commit, fetch the live URL and compare it with the
file in the commit:
  - changed page: the live bytes must equal the commit's bytes (whitespace-insensitive)
  - deleted page: the live URL must answer 404
Exit 1 on any failure. A status-only check passes a stale page; this does not.

  python3 /tmp/servecheck.py [--range HEAD~1..HEAD] [--probe-page P --probe-text T]
"""
import os, pathlib, random, re, subprocess, sys, time, urllib.error, urllib.request

BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda"
REPO = str(pathlib.Path(__file__).resolve().parent.parent)


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True).stdout


def changed_pages(rng):
    out = git("diff", "--name-status", rng, "--", "r/")
    pages = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status, path = parts[0], parts[-1].strip()
        if path.endswith("/index.html"):
            pages.append((status, path))
    return pages


def norm(t):
    return re.sub(r"\s+", " ", t).strip()


def first_diff(live, local):
    a, b = norm(live), norm(local)
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            return "first difference at char %d: live %r vs commit %r" % (
                i, a[max(0, i - 40):i + 40], b[max(0, i - 40):i + 40])
    return "live is %d chars, commit is %d" % (len(a), len(b))


def live_url(path):
    m = re.match(r"r/([^/]+)/index\.html$", path)
    if m:
        return BASE + "/r/%s/?sc=%d" % (m.group(1), random.randint(1, 10 ** 9))
    return BASE + "/" + path


def fetch(u, tries=3):
    last = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(u, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            raise e
        except Exception as e:
            last = e
            time.sleep(5)
    raise last


def main():
    args = sys.argv[1:]
    rng = args[args.index("--range") + 1] if "--range" in args else "HEAD~1..HEAD"
    probe_page = args[args.index("--probe-page") + 1] if "--probe-page" in args else None
    probe_text = args[args.index("--probe-text") + 1] if "--probe-text" in args else None
    pages = changed_pages(rng)
    if not pages:
        print("servecheck: no page changes in", rng, "- nothing to prove")
        return 0
    fails = []
    for status, path in pages:
        u = live_url(path)
        local_path = pathlib.Path(os.path.join(REPO, path))
        if status == "D" or not local_path.exists():
            try:
                body = fetch(u, tries=1)
                if body:
                    fails.append("%s: deleted in this commit but the live URL still serves content" % path)
                else:
                    print("checked %s (deleted, live empty)" % path)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    print("checked %s (deleted, live 404)" % path)
                else:
                    fails.append("%s: deleted page answers %s, expected 404" % (path, e.code))
            except Exception as e:
                fails.append("%s: deleted page check failed (%s)" % (path, e))
            continue
        try:
            html = fetch(u)
        except Exception as e:
            fails.append("%s: could not fetch live page (%s)" % (path, e))
            continue
        local = local_path.read_text(encoding="utf-8")
        if norm(html) == norm(local):
            print("checked %s (live bytes match the commit)" % path)
        else:
            fails.append("%s: live page differs from this commit's bytes (%s)" % (path, first_diff(html, local)))
    if probe_page and probe_text:
        html = fetch(live_url(probe_page))
        if probe_text not in html:
            fails.append("%s: live page is missing required text: %r" % (probe_page, probe_text[:80]))
        else:
            print("probe: %s serves %r" % (probe_page, probe_text[:40]))
    if fails:
        for f in fails[:25]:
            print("FAIL:", f)
        print("servecheck: FAIL (%d)" % len(fails))
        return 1
    print("servecheck: PASS (%d page(s) serve the new bytes)" % len(pages))
    return 0


if __name__ == "__main__":
    sys.exit(main())
