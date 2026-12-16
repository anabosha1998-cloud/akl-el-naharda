#!/usr/bin/env python3
"""lastmod comes from the page's own history, never from the clock.

Each sitemap <lastmod> is the date of the last commit that actually changed the page's content:
the newest commit whose page text differs from its parent's. A cache-key stamp rewrites every page
without changing a word, so it is skipped; a page nobody touched keeps its old date; a page with no
history loses the field instead of carrying an invented date.

    python3 tools/sitemaplastmod.py            # show the differences only
    python3 tools/sitemaplastmod.py --write    # rewrite sitemap.xml
    python3 tools/sitemaplastmod.py --check    # exit 1 if sitemap.xml is not what history says
"""
import hashlib, re, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRITE = "--write" in sys.argv
CHECK = "--check" in sys.argv
SM = ROOT / "sitemap.xml"
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"
TOKEN = re.compile(r"\?v=[0-9a-f]{8}")


def git(*a):
    return subprocess.run(["git"] + list(a), cwd=str(ROOT), capture_output=True, text=True).stdout


def history():
    """path -> [(commit date, blob)] newest first, for every html file ever committed."""
    out = git("log", "--no-renames", "--diff-filter=AM", "--format=@%H %cs", "--raw", "--", "*.html")
    per, date = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            date = line.split()[1]
            continue
        if not line.startswith(":"):
            continue
        parts = line.split()
        if len(parts) < 6:
            continue
        path, blob = parts[-1], parts[3]
        if path.startswith("docs/") or not path.endswith(".html"):
            continue
        per.setdefault(path, []).append((date, blob))
    return per


def content_hash(blobs):
    """One hash per blob with cache keys stripped, so a token-only rewrite hashes the same.

    Streamed through one cat-file process: a page's blobs are read one at a time and only the
    hash is kept, so a long history costs no memory.
    """
    want = sorted(set(blobs))
    hashes = {}
    if not want:
        return hashes
    p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=str(ROOT), stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    try:
        for blob in want:
            p.stdin.write((blob + "\n").encode())
            p.stdin.flush()
            header = p.stdout.readline().split()
            if len(header) < 3:
                continue
            size = int(header[2])
            body = p.stdout.read(size)
            p.stdout.read(1)
            hashes[blob] = hashlib.sha256(TOKEN.sub("", body.decode("utf-8", "ignore")).encode("utf-8")).hexdigest()
    finally:
        p.stdin.close()
        p.wait()
    return hashes


def last_change(entries, hashes):
    for i, (date, blob) in enumerate(entries):
        prev = entries[i + 1][1] if i + 1 < len(entries) else None
        if prev is None or hashes[blob] != hashes[prev]:
            return date
    return None


def url_path(loc):
    rel = loc[len(BASE):] if loc.startswith(BASE) else loc
    rel = rel.strip("/")
    return "index.html" if not rel else rel + "/index.html"



def expected(root=None):
    """url -> the date history gives it, or None when the page has no usable history."""
    per = history()
    hashes = content_hash([b for v in per.values() for _, b in v])
    return {BASE + ("" if p == "index.html" else p[:-len("/index.html")] + "/"):
            last_change(v, hashes) for p, v in per.items()}


def diffs(root=None):
    """[(url, what history says, what the sitemap says)] for every url that disagrees."""
    want = expected()
    xml = SM.read_text(encoding="utf-8")
    out = []
    for loc, lastmod in re.findall(r"<url><loc>([^<]+)</loc>(?:<lastmod>([^<]*)</lastmod>)?</url>", xml):
        w = want.get(loc)
        if w is None and lastmod:
            out.append((loc, "no lastmod (no page history)", lastmod))
        elif w is not None and lastmod != w:
            out.append((loc, w, lastmod or "no lastmod"))
    return out


def history_available():
    """A shallow clone has no history to read, so the check says so instead of failing pages."""
    r = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=str(ROOT),
                       capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.strip() == "true":
        return False
    return bool(git("log", "-1", "--format=%h").strip())


def main():
    per = history()
    xml = SM.read_text(encoding="utf-8")
    blobs = [b for v in per.values() for _, b in v]
    hashes = content_hash(blobs)
    dates = {path: last_change(v, hashes) for path, v in per.items()}
    changed = dropped = 0

    def fix(m):
        nonlocal changed, dropped
        loc = m.group(1)
        path = url_path(loc)
        want = dates.get(path)
        if want is None:
            if m.group(2):
                dropped += 1
            return "<url><loc>%s</loc></url>" % loc
        if m.group(2) != "<lastmod>%s</lastmod>" % want:
            changed += 1
        return "<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (loc, want)

    new = re.sub(r"<url><loc>([^<]+)</loc>(<lastmod>[^<]*</lastmod>)?</url>", fix, xml)
    print("sitemaplastmod: %d url(s) with a new date, %d dropped for having no history" % (changed, dropped))
    if CHECK:
        if new != xml:
            print("sitemaplastmod: sitemap.xml is not what the page history says - run --write")
            return 1
        print("sitemaplastmod: every lastmod matches the page's own history")
        return 0
    if WRITE:
        if new != xml:
            SM.write_text(new, encoding="utf-8")
            print("sitemaplastmod: sitemap.xml written")
        else:
            print("sitemaplastmod: nothing to write")
        return 0
    for a, b in zip(xml.splitlines(), new.splitlines()):
        if a != b:
            print("  - " + a)
            print("  + " + b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
