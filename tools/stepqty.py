import re,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
AR='٠١٢٣٤٥٦٧٨٩'
def num(w):
    w=(w or '').strip()
    if not w: return None
    fw={'نص':0.5,'نصف':0.5,'ربع':0.25,'ثلث':1/3}
    if w in fw: return fw[w]
    t=''.join(str(AR.index(c)) if c in AR else c for c in w)
    try: return float(t)
    except: return None
DUAL={'كوبين':2,'كوبان':2,'ملعقتين':2,'ملعقتان':2,'فصين':2,'فصان':2,'حبتين':2,'حبتان':2}
NORM=[('معلقتين كبار','2 ملعقة كبيرة'),('معلقتين صغار','2 ملعقة صغيرة'),
      ('ملعقتين كبار','2 ملعقة كبيرة'),('ملعقتين صغار','2 ملعقة صغيرة'),
      ('ملعقة ونصف','1.5 ملعقة كبيرة'),('كوبين','2 كوب'),('كوبان','2 كوب'),
      ('كوب ونص','1.5 كوب'),('نصف كوب','نص كوب')]
def parse_qty(q):
    q=(q or '').strip()
    for a,b in NORM:
        if a in q: q=q.replace(a,b)
    for k,v in DUAL.items():
        if q.startswith(k):
            if 'ملعقة كبيرة' in q: return (v*3,'v')
            if 'كوب' in k: return (v*48,'v')
            if 'ملعقة' in k: return (v,'v')
            return (v,'c')
    m=re.search(r'([\d٠-٩]+)\s*(جم|جرام)',q)
    if m: return (num(m.group(1)),'w')
    if 'كيلو' in q:
        mm=re.match(r'(نص|نصف|ربع|[\d٠-٩]+)?\s*كيلو',q)
        a=num(mm.group(1)) if mm and mm.group(1) else 1.0
        return (a*1000,'w')
    if 'كوب' in q:
        mm=re.match(r'(نص|نصف|ربع|[\d٠-٩]+)?\s*كوب',q)
        a=num(mm.group(1)) if mm and mm.group(1) else 1.0
        return (a*48,'v')
    if 'ملعقة كبيرة' in q:
        mm=re.match(r'(نص|نصف|ربع|[\d٠-٩]+)?\s*ملعقة كبيرة',q)
        a=num(mm.group(1)) if mm and mm.group(1) else 1.0
        return (a*3,'v')
    if 'ملعقة صغيرة' in q:
        mm=re.match(r'(نص|نصف|ربع|[\d٠-٩]+)?\s*ملعقة صغيرة',q)
        a=num(mm.group(1)) if mm and mm.group(1) else 1.0
        return (a,'v')
    return None
def rows(vis):
    u=re.search(r'<ul class="ings">(.*?)</ul>',vis,re.S)
    out=[]
    if not u: return out
    for li in re.findall(r'<li[^>]*>.*?</li>',u.group(1),re.S):
        q=re.search(r'<bdi>([^<]*)</bdi>',li); n=re.search(r'ing-n">([^<]*)<',li)
        if not n: continue
        qq=q.group(1).strip() if q else ''
        out.append((qq,n.group(1),parse_qty(qq)))
    return out
ALIAS={'لبن':'حليب','مية':'ماء','ميه':'ماء','سمنة':'سمن','مرقة':'مرق'}
def toks(s):
    out=[]
    for x in re.sub(r'[^\w\u0600-\u06FF ]',' ',s).split():
        if len(x)<=2: continue
        out.append(ALIAS.get(x,x))
    return out
def hits(vis):
    R=rows(vis)
    o=re.search(r'<ol class="steps">(.*?)</ol>',vis,re.S)
    if not o: return []
    bad=[]
    for i,li in enumerate(re.findall(r'<li[^>]*>.*?</li>',o.group(1),re.S),1):
        t=re.sub(r'<[^>]+>',' ',li)
        for m in re.finditer(r'(?:^|\s)[وبلف]?(نص|نصف|ربع|ثلث|[\d٠-٩]+)?\s*(كوبين|كوبان|كوب|أكواب|ملعقة صغيرة|ملاعق صغيرة|ملعقة كبيرة|ملاعق كبيرة|كيلوجرام|كيلو|جرام|جم)(?:\s+من)?\s+(ال)?([\w\u0600-\u06FF]+(?:\s+[\w\u0600-\u06FF]+)?)',t):
            pre,unit,after=m.group(1),m.group(2),m.group(4)
            sp=parse_qty(((pre+' ') if pre else '')+unit)
            if not sp: continue
            tt=toks(after)[:2]
            cand=[r for r in R if any(x in toks(r[1]) for x in tt) and r[2]]
            if len(cand)!=1: continue
            for q0,name,rp in cand:
                nt=toks(name)
                if not nt or not tt: continue
                if not any(x in nt for x in tt): continue
                if not rp: continue
                if rp[1]!=sp[1]: break
                ratio=sp[0]/rp[0] if rp[0] else 0
                if ratio>1.33:
                    bad.append((i,((pre or '')+' '+unit).strip(),name,q0,'x%.2f'%ratio)); break
    return bad
if __name__=='__main__':
    tot=0; allb=[]
    for p in sorted((ROOT/'r').glob('*/index.html')):
        vis=re.sub(r'<script.*?</script>','',p.read_text(encoding='utf-8'),flags=re.S)
        b=hits(vis)
        if b:
            tot+=1; allb.append((p.parent.name,b))
    for n,b in allb: print(n,b[:2])
    print('pages with hits',tot,'total hits',sum(len(b) for _,b in allb))
