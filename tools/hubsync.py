"""Rebuild hub cards, ItemList and recipe counters from data.js; sync index/search totals."""
import json, re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
SECS = ["masry","helw","snacks","italy","faransi","lubnani","iraqi","turath","saudi","saudi-helw","emirati"]
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"

sys.path.insert(0, str(ROOT / 'tools'))
from relate import mins_txt, serve_txt   # قاعدة الجمع واحدة في الموقع كله، مش نسخة تانية هنا


def rcard(r):
    rid=r['id']; title=r['t']; tm=mins_txt(r.get('ctime') or ('%d دقيقة' % r['time'])); cn=r['cname']; color=r.get('color','#D7442B')
    sv=r['serves'] if isinstance(r['serves'],str) else serve_txt(r['serves'])
    return ('<a class="rcard" href="../r/%s/" style="--c:%s">\n'
            '  <span class="rcard-emoji" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 18h28a14 14 0 0 1-28 0Zm8-5q-2-3 0-7m6 7q-2-3 0-8m6 8q-2-3 0-7m-14 25h16" stroke-linecap="round" stroke-linejoin="round"/></svg></span>\n'
            '  <span class="rcard-body">\n'
            '    <b class="rcard-title">%s</b>\n'
            '    <span class="rcard-meta">\n'
            '      <span>%s</span>\n      <span>الكمية: %s</span>%s\n'
            '    </span>\n    <span class="rcard-cuis">%s</span>\n  </span>\n'
            '  <button class="fav-btn" data-fav="%s" aria-label="أضيفي للمفضلة" type="button">♡</button>\n</a>' %
            (rid, color, title, tm, sv, ('\n      <span>%s</span>' % r['crest']) if r.get('crest') else '', cn, rid))

raw=(ROOT/'assets/data.js').read_text(encoding='utf-8')
recs,_=json.JSONDecoder().raw_decode(raw[raw.index('['):])
total=len(recs)
for sec in SECS:
    p=ROOT/sec/'index.html'
    if not p.exists(): continue
    recs_sec=[r for r in recs if r.get('slug')==sec]
    h=p.read_text(encoding='utf-8')
    # cards
    i=h.index('<div class="rlist">')
    depth=1; k=i+len('<div class="rlist">')
    while depth>0 and k<len(h):
        o=h.find('<div', k); c=h.find('</div>', k)
        if c<0: break
        if o>=0 and o<c: depth+=1; k=o+4
        else: depth-=1; k=c+6
    j=k-6
    h=h[:i]+'<div class="rlist">\n'+"\n".join(rcard(r) for r in recs_sec)+'\n'+h[j:]
    # counters in text
    h=re.sub(r'(\d+)\s+وصف[ا]?(?:ة|ت)', lambda m: str(len(recs_sec))+' وصفة', h)
    # json-ld ItemList
    m=re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
    d=json.loads(m.group(1))
    for node in d.get('@graph',[]):
        if node.get('@type')=='ItemList':
            node['numberOfItems']=len(recs_sec)
            node['itemListElement']=[{"@type":"ListItem","position":k+1,"name":r['t'],"url":BASE+"r/%s/"%r['id']} for k,r in enumerate(recs_sec)]
    h=h[:m.start(1)]+json.dumps(d,ensure_ascii=False,separators=(',',':'))+h[m.end(1):]
    p.write_text(h,encoding='utf-8')
    print(sec,'cards',len(recs_sec))
for rel in ('index.html','search/index.html'):
    p=ROOT/rel
    if not p.exists(): continue
    h=p.read_text(encoding='utf-8')
    h=re.sub(r'(\d+)\s+وصف[ا]?(?:ة|ت)', lambda m: str(total)+' وصفة', h)
    p.write_text(h,encoding='utf-8')

# عدادات الصفحة الرئيسية وكروت الأقسام من نفس البيانات اللي بتغذي ItemList
counts = {sec: sum(1 for r in recs if r.get('slug') == sec) for sec in SECS}
home = ROOT / 'index.html'
if home.exists():
    h = home.read_text(encoding='utf-8')
    for sec, n in counts.items():
        h = re.sub(r'(<a class="ccard" href="%s/"[^>]*>(?:(?!</a>).)*?<span class="ccount">[^<]*?:\s*)\d+' % sec,
                   lambda m, n=n: m.group(1) + str(n), h, flags=re.S)
    h = re.sub(r'(<p class="htotal">)\d+', lambda m: m.group(1) + str(total), h)
    h = re.sub(r'(content=")\d+( وصفة)', lambda m: m.group(1) + str(total) + m.group(2), h)
    home.write_text(h, encoding='utf-8')
    print('home counters from data:', sum(counts.values()), 'across', len(counts), 'sections')

print('total',total)

# كروت صفحة البحث بتتولد من نفس البيانات، وإلا بتفضل بالوقت القديم بعد أي تعديل
import subprocess as _sp, sys as _sys
_r = _sp.run([_sys.executable, str(ROOT / 'tools' / 'searchcards.py'), '--write'],
             capture_output=True, text=True)
print(_r.stdout.strip() or _r.stderr.strip())
# a crashed rebuild used to be printed as text and the publish carried on with the old cards
if _r.returncode != 0:
    _sys.exit('hubsync: the search-card rebuild FAILED (exit %d), nothing published' % _r.returncode)
