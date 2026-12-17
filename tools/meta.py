import re,sys,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent; AR="٠١٢٣٤٥٦٧٨٩"
def num(x): return int("".join(str(AR.index(c)) if c in AR else c for c in x))
def fields(vis):
    t=re.search(r'<bdi>([٠-٩0-9]+)</bdi></b><span>دقيقة</span>',vis)
    s=re.search(r'<bdi>([٠-٩0-9]+)</bdi></b><span>أفراد</span>',vis)
    c=re.search(r'<bdi>([٠-٩0-9]+) ج</bdi>',vis)
    u=re.search(r'<ul class="ings">(.*?)</ul>',vis,re.S)
    n=len(re.findall(r'<li[^>]*>',u.group(1))) if u else 0
    if not(t and s and c and n): return None
    return num(t.group(1)),num(s.group(1)),num(c.group(1)),n
def fix(p,write=False):
    s=p.read_text(encoding='utf-8')
    vis=re.sub(r'<script.*?</script>','',s,flags=re.S)
    title=re.search(r'<h1[^>]*>(.*?)</h1>',vis,re.S).group(1).strip()
    f=fields(vis)
    if not f: return 'skip'
    tm,sv,co,n=f
    meta=f'{title} بالمقادير والخطوات: {tm} دقيقة، {sv} أفراد، تكلفة تقديرية {co} جنيه. {n} مكوّن أساسي.'
    og=f'{tm} دقيقة · {sv} أفراد · حوالي {co} جنيه. المقادير والخطوات كاملة.'
    s2=re.sub(r'(<meta name="description" content=")[^"]*(")',lambda m:m.group(1)+meta+m.group(2),s,count=1)
    s2=re.sub(r'(<meta property="og:description" content=")[^"]*(")',lambda m:m.group(1)+og+m.group(2),s2,count=1)
    def ld(m):
        try: d=json.loads(m.group(2))
        except Exception: return m.group(0)
        for node in d.get('@graph',[]):
            if node.get('@type')=='Recipe': node['description']=meta
        return m.group(1)+json.dumps(d,ensure_ascii=False,separators=(",",":"))+m.group(3)
    s2=re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)',ld,s2,flags=re.S)
    changed=s2!=s
    if write and changed: p.write_text(s2,encoding='utf-8')
    return 'changed' if changed else 'ok'
if __name__=='__main__':
    write='--write' in sys.argv
    args=[a for a in sys.argv[1:] if not a.startswith('--')]
    pages=[ROOT/'r'/a/'index.html' for a in args] if args else sorted(ROOT.glob('r/*/index.html'))
    from collections import Counter
    c=Counter()
    for p in pages:
        r=fix(p,write); c[r]+=1
        if r=='changed' and args: print('changed',p.parent.name)
    print(dict(c))
