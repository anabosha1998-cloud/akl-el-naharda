"""Rebuild hub cards, ItemList and recipe counters from data.js; sync index/search totals."""
import json, re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
SECS = ["masry","helw","snacks","italy","faransi","lubnani","iraqi","turath","saudi","saudi-helw"]
BASE = "https://anabosha1998-cloud.github.io/akl-el-naharda/"

def rcard(r):
    rid=r['id']; title=r['t']; tm=r['time']; cn=r['cname']; color=r.get('color','#D7442B')
    sv=r['serves'] if isinstance(r['serves'],str) else '%d أفراد' % r['serves']
    return ('<a class="rcard" href="../r/%s/" style="--c:%s">\n'
            '  <span class="rcard-emoji" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 18h28a14 14 0 0 1-28 0Zm8-5q-2-3 0-7m6 7q-2-3 0-8m6 8q-2-3 0-7m-14 25h16" stroke-linecap="round" stroke-linejoin="round"/></svg></span>\n'
            '  <span class="rcard-body">\n'
            '    <b class="rcard-title">%s</b>\n'
            '    <span class="rcard-meta">\n'
            '      <span>%d دقيقة</span>\n      <span>الكمية: %s</span>\n'
            '    </span>\n    <span class="rcard-cuis">%s</span>\n  </span>\n'
            '  <button class="fav-btn" data-fav="%s" aria-label="أضيفي للمفضلة" type="button">♡</button>\n</a>' %
            (rid, color, title, tm, sv, cn, rid))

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
    h=re.sub(r'(\d+) وصفة', lambda m: str(len(recs_sec))+' وصفة', h)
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
    h=re.sub(r'(\d+) وصفة', lambda m: str(total)+' وصفة', h)
    p.write_text(h,encoding='utf-8')
print('total',total)
