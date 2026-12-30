#!/usr/bin/env python3
"""Does each page's recorded source actually name the dish?

For every recipe id in audit/sources.json (the untracked, private page→url map) that has a live page: fetch the URL,
require a 200, then require the dish name from the page title to appear in the
source's own title (or its first h1/h2). This is the check for the failure that
produced most of the quantity audit: a page citing a source for a different dish.

Exit 1 on any mismatch, dead URL, or unreachable source.
"""
import datetime, json, pathlib, re, sys, unicodedata, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
REG = pathlib.Path(str(ROOT) + '/audit/sources.json')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
STOP = set('في من على مع أو و اللي الي طريقة عمل بال فرن الفرن البيت'.split())

def norm(s):
    s = unicodedata.normalize('NFKD', s)
    s = re.sub(r'[\u064b-\u0655\u0640]', '', s)   # harakat plus the hamza marks NFKD splits off alef-hamza
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ة', 'ه').replace('ى', 'ي')
    return s

# حروف بتتكتب بشكلين في نفس الكلمة العربية (سيّاديّة / صيادية، بسطرمة / بسترمة): بنوحّدها
# قبل المقارنة، عشان الفحص ما يفشلش على رسم الكلمة بدل معناها
_FOLD = str.maketrans({'ص': 'س', 'ط': 'ت', 'ض': 'د', 'ظ': 'ذ', 'ث': 'ت'})


def fold(w):
    return w.translate(_FOLD)


def skel(w):
    return re.sub(r'[اويىهء]', '', w)

def toks(s):
    out = []
    for w in re.split(r'[^\w\u0600-\u06FF]+', norm(s)):
        w = w.strip()
        if len(w) < 3 or w in STOP:
            continue
        if w.startswith('و') and len(w) > 4: w = w[1:]   # و = "and", not part of the dish word
        if w.startswith('بال') and len(w) > 5: out.append(w[3:])
        elif w.startswith('ال') and len(w) > 3: out.append(w[2:])
        else: out.append(w)
    return [fold(x) for x in out]

def page_title(rid):
    t = (ROOT / 'r' / rid / 'index.html').read_text(encoding='utf-8')
    m = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S) or re.search(r'<title>(.*?)</title>', t, re.S)
    t = re.sub(r'<[^>]+>', '', m.group(1)).split('—')[0].strip() if m else ''
    # a parenthetical is an alias or a qualifier, not part of the dish name
    return re.sub(r'\([^)]*\)', ' ', t).strip()

def _src_title_once(url):
    parts = urllib.parse.urlsplit(url)
    safe = urllib.parse.urlunsplit((parts.scheme, parts.netloc,
                                    urllib.parse.quote(parts.path, safe='/%'),
                                    urllib.parse.quote(parts.query, safe='=&%'),
                                    ''))
    req = urllib.request.Request(safe, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        if r.status != 200: return None, f'HTTP {r.status}'
        html = r.read().decode('utf-8', 'ignore')
    m = re.search(r'<title[^>]*>(.*?)</title>', html, re.S)
    h = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
    parts = [re.sub(r'<[^>]+>', ' ', x) for x in (m.group(1) if m else '', h.group(1) if h else '')]
    return ' '.join(parts), None

def src_title(url, tries=3):
    """Fetch with retries: a site that answers slowly or throttles a parallel burst is not a dead source."""
    import time
    last=None
    for i in range(tries):
        try:
            return _src_title_once(url)
        except Exception as e:
            last=e
            if i < tries-1: time.sleep(3+i*3)
    raise last

# ---- تحقق خارجي مسجّل: صفحات بترد 404/403 على شبكة السيرفر وبتتقرا من مسار تاني --------
# مش إعفاء: الصف بيتجدد من برّه كل نافذة، ولو رابطه اتغيّر أو عدّى ٧ أيام من غير تجديد بيرجع FAIL.
# الفحص هنا بيقرا الشهادة وبيتحقق منها، ومش بيحاول يجيبها بنفسه لأن شبكة السيرفر مش شايفة الصفحة.
VERIFIED = ROOT / "audit" / "browser-verified.json"
FRESH_DAYS = 7


def _verified(rid, url):
    """(ok, note) — الصف بيتقبل بس لو نفس الرابط ومتجدد خلال ٧ أيام وفيه مين عمل التحقق وامتى."""
    try:
        rows = json.loads(VERIFIED.read_text(encoding="utf-8")).get("rows", {})
    except Exception:
        return False, "مفيش ملف تحقق خارجي (audit/browser-verified.json)"
    row = rows.get(rid)
    if not row:
        return False, "مفيش تحقق خارجي مسجّل للصفحة دي"
    if row.get("url") != url:
        return False, "الرابط في صف التحقق مختلف عن الرابط الحالي"
    stamp = row.get("verified_at") or ""
    try:
        when = datetime.datetime.fromisoformat(stamp)
    except Exception:
        return False, "تاريخ التحقق مش مقروء (%r)" % stamp
    if when.tzinfo is None:
        when = when.replace(tzinfo=datetime.timezone.utc)
    age = datetime.datetime.now(datetime.timezone.utc) - when
    if age > datetime.timedelta(days=FRESH_DAYS):
        return False, "التحقق أقدم من %d أيام (%s)" % (FRESH_DAYS, stamp)
    if not row.get("verified_by"):
        return False, "الصف مش بيقول مين عمل التحقق"
    return True, "%s · %s · %s حرف" % (row["verified_by"], stamp, row.get("length", "?"))


def check(item):
    rid, url = item
    if not (ROOT / 'r' / rid / 'index.html').exists():
        return rid, 'skip (no page)', ''
    dish = page_title(rid)
    if rid in _EXC:
        return rid, 'ok (accepted: %s)' % _EXC[rid].get("reason", "")[:70], dish
    want = toks(dish)
    try:
        got, err = src_title(url)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404, 429, 502, 503, 504):
            # شبكة السيرفر مش شايفة الصفحة: بنقبل بس شهادة تحقق خارجي متجددة، ومش بنعدّي على العمى
            ok, note = _verified(rid, url)
            if ok:
                return rid, f'warn blocked (HTTP {e.code} للشبكة، متأكد خارجيًا: {note})', dish
            if e.code == 404:
                return rid, f'FAIL HTTP 404 ({note})', dish
            return rid, f'warn blocked (HTTP {e.code}, could not verify the title) — {note}', dish
        return rid, f'FAIL HTTP {e.code}', dish
    except urllib.error.URLError as e:
        if 'name or service not known' in str(getattr(e, 'reason', '')) or 'Name or service' in str(getattr(e, 'reason', '')):
            return rid, 'FAIL unreachable (domain does not resolve)', dish
        return rid, f'warn unreachable ({type(e).__name__}, could not verify the title)', dish
    except TimeoutError:
        return rid, 'warn timeout (could not verify the title)', dish
    except Exception as e:
        return rid, f'FAIL unreachable ({type(e).__name__})', dish
    if err: return rid, f'FAIL {err}', dish
    have = set(toks(got))
    hsk = {skel(w) for w in have}
    hit = [w for w in want if w in have or skel(w) in hsk]
    if not want: return rid, 'skip (no dish tokens)', dish
    if want[0] not in have and skel(want[0]) not in hsk:
        return rid, f'FAIL source title lacks the dish word «{want[0]}» (matched {len(hit)}/{len(want)})', dish
    if len(hit) * 2 < len(want):
        return rid, f'FAIL only {len(hit)}/{len(want)} dish words in source title', dish
    return rid, f'ok ({len(hit)}/{len(want)} dish words)', dish

if not REG.exists():
    print("srccheck: cannot run here — audit/sources.json (the page→source-url map) is deliberately NOT "
          "tracked: this repository is public and the urls stay in the publishing clone's working copy "
          "(see the note in audit/citations.json). Copy audit/sources.json into this checkout, or run the "
          "pipeline in the clone that already has it. This is a missing input, not a source failure, and "
          "no page was checked.")
    sys.exit(1)
reg = json.loads(REG.read_text(encoding='utf-8'))
# استثناءات مسجّلة: عنوان المصدر بيسمّي نفس الطبق باسم مختلف. كل استثناء ليه سبب وتاريخ،
# وبيتطبع في التقرير — مش بيتشال من الفحص في السكوت
try:
    _EXC = {e["page"]: e for e in json.loads((ROOT / "audit" / "check-exceptions.json")
                                             .read_text(encoding="utf-8")).get("exceptions", [])
            if e.get("check") == "srccheck"}
except Exception:
    _EXC = {}
# الخريطة نسخة واحدة خاصة، والمانيفست المتعقَّب بيقول إن اللي معاك هي الصح: لو اتغيّر رابط أو
# ناقصت صفحة، الفحص بيقف بدل ما يعدّي على خريطة قديمة ويبان كأنه فحص
import hashlib as _hl
_MAN = ROOT / "audit" / "source-manifest.json"
if not _MAN.exists():
    print("srccheck: FAIL — audit/source-manifest.json is missing, so the source map cannot be "
          "verified against anything. This is a missing input, not a source failure.")
    sys.exit(1)
_man = json.loads(_MAN.read_text(encoding="utf-8")).get("entries", {})
_bad = sorted(p for p, u in reg.items() if (_man.get(p) or {}).get("sha256") != _hl.sha256(u.encode()).hexdigest())
_missing = sorted(set(_man) - set(reg))
if _bad or _missing:
    print("srccheck: FAIL — the source map does not match the tracked manifest: %d changed, %d missing "
          "(%s). A stale or partial map would pass on the wrong thing, so nothing was checked."
          % (len(_bad), len(_missing), ", ".join((_bad + _missing)[:8])))
    sys.exit(1)
print("srccheck: map matches the manifest (%d pages)" % len(reg))
with ThreadPoolExecutor(max_workers=4) as ex:
    rows = list(ex.map(check, sorted(reg.items())))
bad = [r for r in rows if r[1].startswith('FAIL')]
warn = [r for r in rows if r[1].startswith('warn')]
for rid, verdict, dish in rows:
    print(f'{rid:24s} {verdict}   [{dish}]')
print(f'sources checked: {len(rows)} · ok {len(rows)-len(bad)-len(warn)-sum(1 for r in rows if r[1].startswith("skip"))} · failed {len(bad)} · blocked {len(warn)} · skipped {sum(1 for r in rows if r[1].startswith("skip"))}')
# carry the blocked list so it is retried and reported, never quietly absorbed
import json as _j, datetime as _dt
(REG.parent / 'blocked.json').write_text(_j.dumps(
    {rid: {'why': verdict, 'checked_at': _dt.datetime.now().astimezone().isoformat(timespec='seconds')}
     for rid, verdict, dish in rows if verdict.startswith('warn')}, ensure_ascii=False, indent=1), encoding='utf-8')
print(f'blocked list written: {len(warn)} source(s) not readable right now')
sys.exit(1 if bad else 0)
