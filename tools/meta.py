import re,sys,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent; AR="٠١٢٣٤٥٦٧٨٩"
def num(x): return int("".join(str(AR.index(c)) if c in AR else c for c in x))

# قواعد الصيغة نفسها اللي في tools/fix_plurals.py (3-10 جمع، 11+ مفرد، 2 مثنى للأفراد)، مكتوبة هنا
# لأن استيراد fix_plurals بينفّذ الـmain بتاعه. أي تغيير في القواعد يتعمل في الاتنين مع بعض.
PLURAL={'وصفة':'وصفات','مكوّن':'مكوّنات','دقيقة':'دقائق','فرد':'أفراد'}
SINGULAR={'وصفات':'وصفة','مكوّنات':'مكوّن','دقائق':'دقيقة','أفراد':'فرد','فردين':'فرد','مكوّنين':'مكوّن','دقيقتين':'دقيقة','وصفتين':'وصفة'}
DUAL={'وصفة':'وصفتين','مكوّن':'مكوّنين','دقيقة':'دقيقتين','فرد':'فردين'}
def wanted(n,word):
    base=SINGULAR.get(word,word)
    if n==1: return base
    if n==2: return DUAL.get(base,base)
    if 3<=n<=10: return PLURAL.get(base,base)
    return base
def phrase(n, base):
    """عدد في الوصف: اتنين بتتكتب بالمثنى من غير رقم، لأن المثنى نفسه بيقول اتنين.

    ده بيغطي كل الأعداد اللي القالب بيحطها: الوقت (دقيقة/دقيقتين)، الأفراد (فرد/فردين)،
    والمكوّنات (مكوّن/مكوّنين). أي عدد تاني بيفضل رقم + الصيغة.
    """
    if n == 2:
        return DUAL.get(base, base)
    return f'{n} {wanted(n, base)}'


def count_phrase(n):
    """عدد المكوّنات وصفته: «8 مكوّنات أساسية»، «مكوّنين أساسيين»."""
    cnt = wanted(n, 'مكوّن')
    adj = {'مكوّنات': 'أساسية', 'مكوّنين': 'أساسيين'}.get(cnt, 'أساسي')
    return ('مكوّنين' if n == 2 else f'{n} {cnt}'), adj

def fields(vis):
    t=re.search(r'<bdi>([٠-٩0-9]+)</bdi></b><span>دقيقة</span>',vis)
    s=re.search(r'<bdi>([٠-٩0-9]+)</bdi></b><span>أفراد</span>',vis)
    u=re.search(r'<ul class="ings">(.*?)</ul>',vis,re.S)
    n=len(re.findall(r'<li[^>]*>',u.group(1))) if u else 0
    # التكلفة اتشالت من الوصف: مفيش مصدر ليها، والوصف مينفعش يوعد بحاجة مش على الصفحة.
    # الوقت أو الكمية ممكن يغيبوا (مربّى مش «أفراد»، ومقال مش وصفة)، فالوصف بيتغيّر شكله مش بيتشال.
    if not n: return None
    return (num(t.group(1)) if t else None), (num(s.group(1)) if s else None), n
SEP=' بالمقادير والخطوات: '

_DATA = None
def recipes():
    """سجلات data.js بالـid. الشيب مش دايماً مقروء من الصفحة، والرقم الصح موجود هنا."""
    global _DATA
    if _DATA is None:
        txt = (pathlib.Path(__file__).resolve().parent.parent / "assets" / "data.js").read_text(encoding="utf-8")
        start = txt.index("[", txt.index("window.RECIPES"))
        arr, _ = json.JSONDecoder().raw_decode(txt[start:])
        _DATA = {r.get("id"): r for r in arr}
    return _DATA


def values(pid, vis):
    """(الوقت، الأفراد، عدد المكوّنات) للصفحة: من شيبها، ولو مش مقروء من data.js، ولو مش موجود فيهم يتشال.

    الكمية في صفحات المونة (مربّات ومخللات) عدد برطمانات مش أفراد، فمش بنحطها كأفراد حتى لو رقم.
    """
    f = fields(vis)
    if not f:
        return None
    tm, sv, n = f
    # الشيب ممكن يكون بوحدة مش «أفراد» (أرغفة، برطمان، قالب). الوصف الحي بيقولها صح،
    # فلو الشيب مش مقروء بالقاعدة القديمة نسيب الصفحة زي ما هي بدل ما نشيل الكمية.
    if sv is None:
        units = [c.strip() for c in re.findall(r'<bdi>[٠-٩0-9]+</bdi></b><span>([^<]+)</span>', vis)]
        # بعد شيب الوقت، أول شيب تاني هو الكمية نفسها، مش عدد المكوّنات
        if len(units) > 1 and units[0] == 'دقيقة' and units[1] not in ('أفراد', 'فرد', 'فردين'):
            return None
    rec = recipes().get(pid) or {}
    if tm is None and isinstance(rec.get("time"), int):
        tm = rec["time"]
    if sv is None:
        rs = rec.get("serves")
        if isinstance(rs, int) and "مونة" not in (rec.get("tags") or []):
            sv = rs
    return tm, sv, n

def tail(tm,sv,n):
    """ذيل الوصف وog من الخانات اللي الصفحة بتعرضها فعلًا. الشكل بيتغيّر مع اللي موجود."""
    cnt,adj=count_phrase(n)
    if tm and sv:
        mins=phrase(tm,'دقيقة'); ppl=phrase(sv,'فرد')
        return (f'{mins}، {ppl}. {cnt} {adj}.',
                f'{mins} · {ppl}. المقادير والخطوات كاملة.')
    if sv:
        ppl=phrase(sv,'فرد')
        return (f'{cnt} {adj}، والكمية تكفي {ppl}.',
                f'{cnt} {adj} · الكمية تكفي {ppl}. المقادير والخطوات كاملة.')
    if tm:
        mins=phrase(tm,'دقيقة')
        return (f'{mins}، و{cnt} {adj}.',
                f'{mins} · {cnt} {adj}. المقادير والخطوات كاملة.')
    return (f'{cnt} {adj}.', f'{cnt} {adj}. المقادير والخطوات كاملة.')

def fix(p,write=False):
    s=p.read_text(encoding='utf-8')
    vis=re.sub(r'<script.*?</script>','',s,flags=re.S)
    title=re.search(r'<h1[^>]*>(.*?)</h1>',vis,re.S).group(1).strip()
    # عنوان الوصف ممكن يكون منسّق بإيد («تميس (خبز التميس)») ومش هو h1. لو فيه وصف موجود،
    # بناخد اللي قبل «بالمقادير والخطوات:» زي ما هو، والقواعد بتحكم الذيل بس.
    cur_desc=re.search(r'<meta name="description" content="([^"]*)"',s)
    if cur_desc and SEP in cur_desc.group(1):
        title=cur_desc.group(1).split(SEP)[0]
    f=values(p.parent.name, vis)
    if not f: return 'skip'
    tm,sv,n=f
    head=f'{title} بالمقادير والخطوات: '
    meta=head+tail(tm,sv,n)[0]
    og=tail(tm,sv,n)[1]
    # المقارنة على النص مش على الشكل: إعادة تسلسل JSON-LD بتغيّر التنسيق بس، ومينفعش
    # ده يتعدّى «تغيير» ويكتب 431 صفحة من غير أي فرق مقروء.
    cur_meta=re.search(r'<meta name="description" content="([^"]*)"',s)
    cur_og=re.search(r'<meta property="og:description" content="([^"]*)"',s)
    cur_tw=re.search(r'<meta name="twitter:description" content="([^"]*)"',s)
    cur_ld=None
    mld=re.search(r'<script type="application/ld\+json">(.*?)</script>',s,re.S)
    if mld:
        try:
            for node in json.loads(mld.group(1)).get('@graph',[]):
                if node.get('@type')=='Recipe': cur_ld=node.get('description')
        except Exception: cur_ld=None
    if (cur_meta.group(1) if cur_meta else None)==meta and \
       (cur_og.group(1) if cur_og else None)==og and \
       (cur_tw.group(1) if cur_tw else og)==og and cur_ld==meta:
        return 'ok'
    s2=re.sub(r'(<meta name="description" content=")[^"]*(")',lambda m:m.group(1)+meta+m.group(2),s,count=1)
    s2=re.sub(r'(<meta property="og:description" content=")[^"]*(")',lambda m:m.group(1)+og+m.group(2),s2,count=1)
    # twitter:description بيتطابق مع og دايماً (البوابة بتفحصه)
    s2=re.sub(r'(<meta name="twitter:description" content=")[^"]*(")',lambda m:m.group(1)+og+m.group(2),s2,count=1)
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
