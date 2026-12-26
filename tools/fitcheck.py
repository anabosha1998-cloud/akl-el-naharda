"""A filling has to fit inside what it stuffs."""
import re,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
AR='٠١٢٣٤٥٦٧٨٩'
CAP={'بطاطس':0.75,'بصل':0.70,'كوسة':0.55,'فلفل':0.80,'طماطم':0.65,'باذنجان':0.60,'ورق عنب':1.6,'كرنب':1.0,'كاليماري':0.5,'ديك رومي':1.0}
FAMILY=re.compile(r'mahshi|warak-enab|dolma')
LIMIT=1.8
LOOK=1.4
PIECE={'بطاطس':200,'كرنب':1200,'بصل':150,'كوسة':120,'فلفل':95,'طماطم':100,'باذنجان':250,'ورق عنب':1,'كاليماري':40,'ديك رومي':4500}
STUF={'basal':'بصل','kousa':'كوسة','felfel':'فلفل','tamatem':'طماطم','batenjan':'باذنجان','warak':'ورق عنب','kromb':'كرنب','batates':'بطاطس','kalamari':'كاليماري','dik-roumi':'ديك رومي'}
LIQ=re.compile(r'مرقة|مرق|شوربة|شوربه|ماء|ميّة|مية|سائل')
OPT=re.compile(r'اختياري|اختيارى')
SPICE=re.compile(r'أسود|أبيض|حار|ناشف|يابس|مطحون|بودرة|بهارات|معجون|كمون|نعناع')
def num(w):
    w=(w or '').strip()
    if not w: return None
    for k,v in (('نص',0.5),('نصف',0.5),('ربع',0.25),('ثلث',1/3)):
        if w.startswith(k): return v
    t=''.join(str(AR.index(c)) if c in AR else c for c in w)
    try: return float(t)
    except: return None
def grams(q,name):
    q=(q or '').replace('تقريباً','')
    m=re.search(r'([\d٠-٩.]+)?\s*(نص|نصف|ربع)?\s*(كيلو|كجم|جم|جرام)',q)
    if m:
        a=num(m.group(1)) if m.group(1) else 1.0
        if m.group(2): a=num(m.group(2))
        return a*1000 if ('كيلو' in m.group(3) or 'كجم' in m.group(3)) else a
    m=re.search(r'(نص|نصف|ربع|[\d٠-٩.]+)?\s*كوب',q)
    if m:
        a=num(m.group(1)) if m.group(1) else 1.0
        return a*200 if re.search(r'أرز|رز',name) else a*150
    return None
def rows(vis):
    u=re.search(r'<ul class="ings">(.*?)</ul>',vis,re.S)
    out=[]
    for li in re.findall(r'<li[^>]*>.*?</li>',u.group(1),re.S):
        q=re.search(r'<bdi>([^<]*)</bdi>',li); n=re.search(r'ing-n">([^<]*)<',li)
        if n: out.append(((q.group(1) if q else '').strip(), n.group(1).strip()))
    return out
def check(vis,pid=''):
    dish=[v for kk,v in STUF.items() if kk in pid]
    R=rows(vis); cap=0.0; kinds=[]
    # محشي اللحمة (كتف أو فخذ غنم مفرود) مش محشي خضار: البصل اللي جوّه حشوة
    # مش الوعاء، فما ينفعش يتحسب سعة
    if any(re.search(r'غنم|كتف|فخذ|خروف', n) for q_, n in R):
        return None
    for k,f in CAP.items():
        if dish and k not in dish: continue
        for q,n in R:
            if k in n and not SPICE.search(n):
                g=grams(q,n)
                if g is None:
                    m=re.match(r'^([\d\u0660-\u0669.]+)\s*$',q.strip())
                    if m: g=num(m.group(1))*PIECE.get(k,100)
                if g: cap+=g*CAP[k]; kinds.append(k); break
    if not cap: return None
    k=','.join(dict.fromkeys(kinds)); fill=0.0; parts=[]; opt=0.0; opts=[]
    for q,n in R:
        if any(kk in n for kk in kinds): continue
        if LIQ.search(n): continue
        g=grams(q,n)
        if g is None:
            m=re.match(r'^([\d\u0660-\u0669.]+)\s*$',q.strip())
            if m:
                for kk,v in CAP.items():
                    if kk in n: g=num(m.group(1))*PIECE.get(kk,100); break
                if g is None and re.search(r'بصل',n): g=num(m.group(1))*150
        if not g: continue
        add=0.0
        if re.search(r'أرز|رز',n): add=g*2.5
        elif re.search(r'مفروم|لحمة|كفتة',n): add=g
        elif re.search(r'بقدونس|شبت|كزبرة|طماطم مبشورة|خضرة',n): add=g
        if not add: continue
        if OPT.search(n): opt+=add; opts.append((n,round(add)))
        else: fill+=add; parts.append((n,round(add)))
    if not fill: return None
    sw=cap
    return k,sw,fill,cap,(fill/cap if cap else 0),parts,opt,((fill+opt)/cap if cap else 0)
if __name__=='__main__':
    for p in sorted((ROOT/'r').glob('*/index.html')):
        vis=re.sub(r'<script.*?</script>','',p.read_text(encoding='utf-8'),flags=re.S)
        h1=re.search(r'<h1[^>]*>(.*?)</h1>',vis,re.S)
        if not (FAMILY.search(p.parent.name) or (h1 and 'محشي' in h1.group(1))): continue
        r=check(vis,p.parent.name)
        if r:
            k,sw,fill,cap,ratio,parts,opt,ratio2=r
            flag='  <== OVER' if ratio>LIMIT else ('  <== LOOK' if ratio>=LOOK else '')
            fac='+'.join(f'{kk}:{CAP[kk]:.2f}' for kk in k.split(','))
            extra=f'  (+اختياري {opt:.0f} جم => {ratio2:.2f})' if opt else ''
            print(f'{p.parent.name:24s} {k:8s} stuffer {sw:6.0f} جم  filling {fill:6.0f} جم  cap {cap:6.0f} (factor {fac})  ratio {ratio:4.2f}{flag}{extra}')
