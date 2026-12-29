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
def rest_text(vis):
    """سطر الراحة اللي الصفحة بتحمله («+ 4 ساعات في التتبيلة»)، من غير علامة +.

    وقت الراحة جزء من الوقت الحقيقي للوصفة وموجود على الصفحة نفسها، فالوصف بيقراه
    من الصفحة بدل ما يبقى عنده استثناء مكتوب بالإيد.
    """
    m = re.search(r'<p class="rest-line">([^<]*)</p>', vis)
    if not m:
        return None
    return m.group(1).strip().lstrip('+').strip() or None


def facts_chips(vis):
    """شيب الحقائق بالترتيب: الوقت، الكمية، عدد المكوّنات — اللي موجود منها.

    الشيب بيتقرا من `<ul class="facts">` نفسه مش من نص الصفحة، عشان الكمية اللي رقمها
    مش رقم عادي («12-14»، «برطمان») تتفقرا هي كمان.
    """
    ul = re.search(r'<ul class="facts">(.*?)</ul>', vis, re.S)
    if not ul:
        return []
    return [(m.group(1).strip(), m.group(2).strip())
            for m in re.finditer(r'<bdi>([^<]*)</bdi></b><span>([^<]*)</span>', ul.group(1))]


def phrase(n, base):
    """عدد في الوصف: اتنين بتتكتب بالمثنى من غير رقم، لأن المثنى نفسه بيقول اتنين.

    ده بيغطي كل الأعداد اللي القالب بيحطها: الوقت (دقيقة/دقيقتين)، الأفراد (فرد/فردين)،
    والمكوّنات (مكوّن/مكوّنين). أي عدد تاني بيفضل رقم + الصيغة.
    """
    if isinstance(n, str):
        return n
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
    rec = recipes().get(pid) or {}
    tags = rec.get("tags") or []
    # الكمية هي الشيب اللي في النص، بأي وحدة: أفراد، جرام، أرغفة، برطمان، قطعة، قالب.
    # الوحدة اللي مش أفراد بتتكتب زي ما الشيب بيعرضها بالحرف — مش بتتحول لأفراد،
    # ومش بتسيب الصفحة من غير وصف متولّد ومتفحص.
    if sv is None:
        chips = facts_chips(vis)
        mid = chips[1] if len(chips) >= 3 else None
        if mid and mid[1] not in ('مكوّن', 'مكوّنات', 'مكوّنين'):
            if mid[1] in ('أفراد', 'فرد', 'فردين'):
                # صفحة مونة شيبها بيقول أفراد وهو عدد برطمانات: الوصف مابيدّعيش كمية أفراد
                if "مونة" not in tags:
                    sv = num(mid[0])
            else:
                sv = ('%s %s' % mid).strip()
    if tm is None and isinstance(rec.get("time"), int):
        tm = rec["time"]
    if sv is None:
        rs = rec.get("serves")
        if isinstance(rs, int) and "مونة" not in tags:
            sv = rs
        elif isinstance(rs, str) and rs.strip():
            sv = rs.strip()
    return tm, sv, n

def tail(tm,sv,n,rest=None,rest_in=False):
    """ذيل الوصف وog من الخانات اللي الصفحة بتعرضها فعلًا. الشكل بيتغيّر مع اللي موجود."""
    cnt,adj=count_phrase(n)
    # وقت الراحة بيتكتب في وصف الصفحة بس (og بيفضل قصير).
    # الراحة اللي جوّه خطوة متوقّتة محسوبة أصلاً في الوقت الظاهر، فبنقول «منها» مش «+»
    # (زي المعصوب: 105 دقيقة، منها 25 دقيقة في التلاجة). اللي برّه الخطوات بتتضاف بـ«+».
    _j = '، منها ' if rest_in else ' + '
    # الشيب نفسه بقى بيبدأ بـ«منها» أو «+»، فبنشيل البادئة قبل ما نركّب الجملة (كانت بتطلع «منها منها»)
    _rest_txt = re.sub(r'^(?:منها|\+)\s+', '', rest) if rest else rest
    tm_meta = phrase(tm,'دقيقة') + (_j + _rest_txt if _rest_txt else '') if tm else None
    if tm and sv:
        mins=phrase(tm,'دقيقة'); ppl=phrase(sv,'فرد')
        return (f'{tm_meta}، {ppl}. {cnt} {adj}.',
                f'{mins} · {ppl}. المقادير والخطوات كاملة.')
    if sv:
        ppl=phrase(sv,'فرد')
        return (f'{cnt} {adj}، والكمية تكفي {ppl}.',
                f'{cnt} {adj} · الكمية تكفي {ppl}. المقادير والخطوات كاملة.')
    if tm:
        mins=phrase(tm,'دقيقة')
        return (f'{tm_meta}، و{cnt} {adj}.',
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
    rest=rest_text(vis)
    rest_in=False
    if rest:
        try:
            import rest as _restmod
            rest_in=bool(_restmod.rest_inside(p.parent.name))
        except Exception:
            rest_in=False
    head=f'{title} بالمقادير والخطوات: '
    meta=head+tail(tm,sv,n,rest,rest_in)[0]
    og=tail(tm,sv,n,rest,rest_in)[1]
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
