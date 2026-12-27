/* حلة وملح — منطق الموقع */
(function () {
  function serveTxt(s) {
    var n = Number(s);
    if (!isFinite(n) || n <= 0) return String(s);
    if (n === 1) return 'فرد واحد';
    if (n === 2) return 'فردين';
    if (n >= 3 && n <= 10) return n + ' أفراد';
    return n + ' فرد';
  }
  'use strict';
  var R = window.RECIPES || [];
  var PANTRY = window.PANTRY || [];
  var dishMark = '<svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 18h28a14 14 0 0 1-28 0Zm8-5q-2-3 0-7m6 7q-2-3 0-8m6 8q-2-3 0-7m-14 25h16" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var byId = {};
  R.forEach(function (r) { byId[r.id] = r; });

  /* ---------- تخزين على التليفون ---------- */
  var LS = {
    get: function (k, d) {
      try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; }
    },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  };

  /* ---------- أدوات ---------- */
  function norm(s) {
    return String(s || '')
      .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه')
      .replace(/[ؤئ]/g, 'ء').replace(/\s+/g, ' ')
      .trim().toLowerCase();
  }
  function toast(msg) {
    var t = document.querySelector('.toast');
    if (!t) { t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role','status'); document.body.appendChild(t); }
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(t._tm);
    t._tm = setTimeout(function () { t.classList.remove('show'); }, 2400);
  }
  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  function depth() { return parseInt(document.body.getAttribute('data-depth') || '0', 10); }
  function rel(p) { var d = depth(); return (d === 0 ? './' : '../'.repeat(d)) + p; }
  function pageUrl(r) { return rel('r/' + r.id + '/'); }
  function absUrl(r) {
    var base = location.origin + location.pathname.replace(/[^/]*$/, '');
    var d = depth();
    var prefix = d === 0 ? '' : '../'.repeat(d);
    return location.origin + new URL(prefix + 'r/' + r.id + '/', location.href).pathname;
  }

  /* ---------- المفضلة ---------- */
  var FAV_KEY = 'nakel_favs';
  var favRefresh = null;   /* صفحة المفضلة بتسجّل نفسها هنا، فالكارت بيتشال أول ما القلب يتشال */
  function favs() { return LS.get(FAV_KEY, []); }
  function isFav(id) { return favs().indexOf(id) > -1; }
  function toggleFav(id) {
    var f = favs(), i = f.indexOf(id);
    if (i > -1) f.splice(i, 1); else f.push(id);
    LS.set(FAV_KEY, f);
    paintFavs();
    if (favRefresh) favRefresh();
    toast(i > -1 ? 'اتشالت من المفضلة' : 'اتحفظت في المفضلة');
  }
  function paintFavs() {
    document.querySelectorAll('[data-fav]').forEach(function (b) {
      var on = isFav(b.getAttribute('data-fav'));
      b.classList.toggle('on', on);
      if (b.tagName === 'BUTTON' && !b.hasAttribute('data-shoplist')) {
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        if (b.classList.contains('fav-btn')) b.setAttribute('aria-label', on ? 'شيلها من المفضلة' : 'أضيفي للمفضلة');
        if (b.classList.contains('btn')) b.textContent = on ? '❤️ في المفضلة' : '♡ المفضلة';
      }
    });
  }
  document.addEventListener('click', function (e) {
    var f = e.target.closest('[data-fav]');
    if (f) { e.preventDefault(); e.stopPropagation(); toggleFav(f.getAttribute('data-fav')); return; }
  }, true);

  /* ---------- قائمة المشتريات ---------- */
  // an ingredient is either a plain string or a [quantity, name] pair; a pair must read
  // as "quantity name" everywhere it is shown or copied, never "quantity,name"
  function ingText(n) { return Array.isArray(n) ? n.join(' ') : String(n); }
  // the shopping list leaves out what a kitchen almost always already has, so the list you take to
  // the market is the short one. The page's own rows carry the name, so the check reads them.
  var STAPLE = /^(?:ملح|ملح وفلفل(?: أسود)?|مية|ميّة|ماء|زيت(?: زيتون| نباتي)?|سكر(?: بودرة)?|خل|فلفل(?: أسود| أبيض)?|كمون|شطة|ثوم(?: مفروم| مهروس)?|بصل(?:ة)?|صلصة طماطم)(?:\s|$|\()/;
  function isStaple(name) { return STAPLE.test(String(name).trim()); }
  function shopRows() {
    var out = [];
    document.querySelectorAll('.ings li').forEach(function (li) {
      var n = li.querySelector('.ing-n'), q = li.querySelector('.ing-q');
      if (!n) return;
      var name = n.textContent.trim(), qty = q ? q.textContent.trim() : '';
      out.push({ name: name, line: (qty ? qty + ' ' : '') + name });
    });
    return out;
  }
  function shopList(id) {
    var r = byId[id]; if (!r) return;
    var buy = [], have = [];
    var rows = shopRows();
    if (rows.length) {
      rows.forEach(function (x) { (isStaple(x.name) ? have : buy).push(x.line); });
    } else {
      r.ings.forEach(function (n) { buy.push(ingText(n)); });
    }
    var lines = ['🛒 قائمة مشتريات: ' + r.t, 'لـ ' + serveTxt(r.serves), ''];
    if (buy.length) {
      lines.push('لازم تشتريها:');
      buy.forEach(function (x) { lines.push('• ' + x); });
    }
    if (have.length) {
      lines.push('', 'غالبًا عندك في البيت: ' + have.join('، '));
    }
    lines.push('', 'من موقع حلة وملح');
    var text = lines.join('\n');
    var copied = 'قائمة المشتريات اتنسخت ✓';
    if (navigator.share) {
      navigator.share({ title: 'قائمة مشتريات: ' + r.t, text: text }).catch(function (e) { if (!e || e.name !== 'AbortError') copy(text, copied); });
    } else { copy(text, copied); }
  }
  function copy(text, success) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(success); },
        function () { fallbackCopy(text, success); });
    } else { fallbackCopy(text, success); }
  }
  function fallbackCopy(text, success) {
    var active = document.activeElement;
    var ta = document.createElement('textarea');
    ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    var copied = false;
    try { copied = document.execCommand('copy'); } catch (e) {}
    document.body.removeChild(ta);
    if (active && active.focus) active.focus({preventScroll:true});
    if (copied) toast(success);
    else window.prompt('النسخ التلقائي ما اشتغلش. تقدري تنسخي النص من هنا:', text);
  }
  document.addEventListener('click', function (e) {
    var s = e.target.closest('[data-shoplist]');
    if (s) { shopList(s.getAttribute('data-shoplist')); }
  });

  /* ---------- مشاركة ---------- */
  function shareUrl(r) {
    var d = depth();
    var prefix = d === 0 ? './' : '../'.repeat(d);
    return location.origin + new URL(prefix + 'r/' + r.id + '/', location.href).pathname;
  }
  function shareText(r) {
    return r.t + ' — ' + (r.ctime || r.time + ' دقيقة') + ' · ' + serveTxt(r.serves);
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-share],[data-share-wa],[data-share-fb]');
    if (!b) return;
    var id = b.getAttribute('data-share') || b.getAttribute('data-share-wa') || b.getAttribute('data-share-fb');
    var r = byId[id]; if (!r) return;
    var u = shareUrl(r), txt = shareText(r);
    if (b.hasAttribute('data-share-wa')) {
      window.open('https://wa.me/?text=' + encodeURIComponent(txt + '\n' + u), '_blank');
    } else if (b.hasAttribute('data-share-fb')) {
      window.open('https://www.facebook.com/sharer/sharer.php?u=' + encodeURIComponent(u), '_blank');
    } else if (navigator.share) {
      navigator.share({ title: r.t, text: txt, url: u }).catch(function (e) { if (!e || e.name !== 'AbortError') copy(txt + '\n' + u, 'لينك الوصفة اتنسخ ✓'); });
    } else {
      copy(txt + '\n' + u, 'لينك الوصفة اتنسخ ✓');
    }
  });

  /* ---------- اقتراح اليوم ---------- */
  function dayNumber() {
    var n = new Date();
    var utc = Date.UTC(n.getFullYear(), n.getMonth(), n.getDate());
    return Math.floor((utc - Date.UTC(2024, 0, 1)) / 86400000);
  }
  var lunchMenus = [
    ['molokhia', null, 'ملوخية ورز وفراخ محمّرة'],
    ['koshari', null, 'كشري مصري'],
    ['fasolia-bayda', 'roz-belsheareya', 'فاصوليا بيضا ورز بالشعرية'],
    ['basela-bel-gazar', 'roz-belsheareya', 'بسلة بالجزر ورز بالشعرية'],
    ['bamia', 'roz-belsheareya', 'بامية باللحمة ورز بالشعرية'],
    ['moussaka', 'salata-baladi', 'مسقعة باللحمة وسلطة بلدي'],
    ['sayyadiya', null, 'سمك بلطي ورز صيادية'],
    ['bechamel-pasta', 'salata-baladi', 'مكرونة بشاميل وسلطة بلدي'],
    ['fatta-lahma', null, 'فتّة باللحمة'],
    ['shorbet-ads', 'roz-belsheareya', 'عدس أصفر ورز بالشعرية'],
    ['mahshi-kromb', null, 'محشي كرنب'],
    ['fasolia-khadra', 'roz-belsheareya', 'فاصوليا خضرا ورز بالشعرية']
  ];
  function menuPool() {
    return lunchMenus.map(function (m) {
      var main = byId[m[0]], side = m[1] && byId[m[1]];
      if (!main || (m[1] && !side)) return null;
      var need = main.ingTags.concat(side ? side.ingTags : []).filter(function (tag, i, all) { return all.indexOf(tag) === i; });
      return {id:main.id, main:main, side:side, t:m[2], need:need, time:main.time + (side ? side.time : 0), cheap:isCheap(main) && (!side || isCheap(side))};
    }).filter(Boolean);
  }
  function isCheap(r){ return !!(r && r.tags && r.tags.indexOf('رخيص') > -1); }
  function pickFrom(pool, n) { return pool[((n % pool.length) + pool.length) % pool.length]; }

  function fillDaily() {
    var box = document.getElementById('daily');
    if (!box) return;
    var d = dayNumber(), all = menuPool();
    if (all.length < 3) return;
    var fast = pickFrom(all.slice().sort(function(a,b){return a.time-b.time;}).slice(0,5), d);
    var cheap = pickFrom(all.filter(function(m){return m !== fast && m.cheap;}).slice(0,5), d + 2);
    var picks = LS.get('nakel_pantry', []).filter(function(t){return STAPLES.indexOf(t)<0;});
    var options = all.map(function(m){
      var missing=m.need.filter(function(tag){return picks.indexOf(tag)<0;});
      return {meal:m, missing:missing, have:m.need.length-missing.length};
    });
    var best = null, why = '';
    if (picks.length) {
      var usable = options.filter(function(x){return x.have>0;}).sort(function(a,b){
        return a.missing.length-b.missing.length || b.have-a.have || a.meal.time-b.meal.time;
      });
      // Never hide a complete match merely to avoid a repeated recommendation.
      if (usable.length) {
        best=usable[0];
        var distinct=usable.find(function(x){return x.meal!==fast && x.meal!==cheap && x.missing.length===best.missing.length;});
        if (distinct) best=distinct;
        why=best.missing.length ? 'ناقصك ('+best.missing.length+'): '+best.missing.slice(0,3).map(label).join('، ')+(best.missing.length>3?'، وغيرها':'') : 'المكونات الأساسية عندك حسب اختياراتك';
      }
    }
    if (!best) {
      best=pickFrom(options.filter(function(x){return x.meal!==fast && x.meal!==cheap;}).sort(function(a,b){return a.meal.need.length-b.meal.need.length;}).slice(0,6),d+1);
      why=picks.length ? 'مفيش تطابق مع اللي علّمتي عليه. ده اقتراح عام.' : 'اختاري اللي عندك في «مطبخ الإنقاذ» عشان نطابق المكونات.';
    }
    setCard('dcard-fast', fast, (fast.ctime || fast.time + ' دقيقة') + ' تقريبًا');
    setCard('dcard-cheap', cheap, 'من الأكل الاقتصادي');
    setCard('dcard-pantry', best.meal, why);
  }
  function setCard(cardId, m, meta) {
    var c = document.getElementById(cardId);
    if (!c || !m) return;
    c.querySelector('.dtitle').textContent = m.t;
    c.querySelector('.dmeta').textContent = meta;
    c.querySelector('.dcta').href=pageUrl(m.main);
    var link=c.querySelector('.dside');
    if(m.side){link.href=pageUrl(m.side);link.textContent=m.side.t;link.hidden=false;}
  }
  function paintToday() {
    var t = document.getElementById('todayLabel');
    if (!t) return;
    try {
      var f = new Intl.DateTimeFormat('ar-EG', { weekday: 'long', day: 'numeric', month: 'long' });
      t.textContent = 'اقتراحات ' + f.format(new Date());
    } catch (e) { t.textContent = ''; }
  }

  /* ---------- عندي إيه ---------- */
  var STAPLES = ['salt', 'oil', 'water', 'ice'];
  var labelOf = {};
  PANTRY.forEach(function (p) { p.tags.forEach(function (tg) { if (!labelOf[tg]) labelOf[tg] = p.t; }); });
  function label(tag) { return labelOf[tag] || tag; }

  function matchAll(picked) {
    var set = {};
    picked.forEach(function (t) { set[t] = 1; });
    return R.map(function (r) {
      var need = r.ingTags.filter(function (t) { return STAPLES.indexOf(t) === -1; });
      var missing = need.filter(function (t) { return !set[t]; });
      var have = need.length - missing.length;
      return { recipe: r, need: need, missing: missing, have: have, ratio: need.length ? have / need.length : 0 };
    }).filter(function (m) {
      // a recipe with none of the picked ingredients is not a suggestion, however few it is missing
      return m.have > 0 || m.missing.length === 0;
    }).sort(function (a, b) {
      if (b.have !== a.have) return b.have - a.have;              // most matched ingredients first
      if (a.missing.length !== b.missing.length) return a.missing.length - b.missing.length;
      if (b.ratio !== a.ratio) return b.ratio - a.ratio;
      return a.recipe.time - b.recipe.time;
    });
  }

  function initPantry() {
    var input = document.getElementById('pantryInput');
    if (!input) return;
    var picked = LS.get('nakel_pantry', []);
    var suggest = document.getElementById('pantrySuggest');
    var chipsWrap = document.getElementById('pickedChips');
    var pickedWrap = document.getElementById('pickedWrap');
    var allWrap = document.getElementById('pantryAll');
    var results = document.getElementById('pantryResults');
    var hint = document.getElementById('resultsHint');

    function save() { LS.set('nakel_pantry', picked); }
    function toggle(tag) {
      var i = picked.indexOf(tag);
      if (i > -1) picked.splice(i, 1); else picked.push(tag);
      save(); render();
    }
    function render() {
      document.getElementById('pickedCount').textContent = picked.length;
      pickedWrap.hidden = picked.length === 0;
      chipsWrap.innerHTML = '';
      picked.forEach(function (t) {
        var b = el('button', 'chip on', label(t));
        b.type = 'button'; b.onclick = function () { toggle(t); };
        chipsWrap.appendChild(b);
      });
      allWrap.querySelectorAll('.chip').forEach(function (b) {
        b.classList.toggle('on', picked.indexOf(b.getAttribute('data-tag')) > -1);
      });
      renderResults();
      var jump = document.getElementById('jumpResults');
      if (jump) {
        jump.hidden = picked.length < 2;
        jump.textContent = 'شوفي النتايج (' + results.children.length + ')';
        jump.onclick = function () {
          var rb = document.getElementById('resultsBlock');
          if (rb) {
            rb.focus({preventScroll:true});
            rb.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});
          }
        };
      }
    }
    function renderResults() {
      results.innerHTML = '';
      if (picked.length < 2) {
        hint.textContent = 'علّمي مكوّنين على الأقل عشان نبدأ نقترح.';
        return;
      }
      var all = matchAll(picked);
      var strict = all.filter(function (m) { return m.missing.length <= 2; });
      var good = (strict.length >= 4 ? strict : all).slice(0, 10);
      var perfect = all.filter(function (m) { return m.missing.length === 0; }).length;
      if (!good.length) {
        hint.textContent = 'مفيش وصفة فيها حاجة من اللي علّمتي عليها. جرّبي مكوّن تاني، أو شوفي الاقتراحات تحت.';
        results.innerHTML = '<p class="miss">مفيش تطابق حقيقي مع اختياراتك.</p>';
        return;
      }
      hint.textContent = perfect
        ? 'عندك ' + perfect + ' وصفة تقدري تعمليها كاملة دلوقتي، وأقرب ' + good.length + ' ليكي تحت.'
        : 'أقرب ' + good.length + ' وصفة لمطابخك دلوقتي، اللي عندك فيه أكتر مكوّنات الأول.';
      good.forEach(function (m, idx) {
        var r = m.recipe;
        var a = el('a', 'match' + (idx === 0 && m.missing.length === 0 ? ' best' : ''));
        a.href = pageUrl(r);
        a.style.setProperty('--c', r.color);
        var miss = m.missing.length === 0
          ? '<p class="miss ok">✓ كل المكونات عندك</p>'
          : '<p class="miss">لسه ناقصك: ' + m.missing.map(label).join('، ') + '</p>';
        a.innerHTML =
          (idx === 0 ? '<span class="badge-best">أقرب حاجة</span>' : '') +
          '<span class="match-top"><span class="match-emoji" aria-hidden="true">' + dishMark + '</span>' +
          '<span><b>' + r.t + '</b><span class="mmeta"><span>⏱ ' + r.time + ' د</span><span>' + r.cname + '</span></span></span></span>' +
          miss;
        results.appendChild(a);
      });
    }

    // شريط الشائع
    PANTRY.forEach(function (p) {
      var b = el('button', 'chip', p.t);
      b.type = 'button';
      b.setAttribute('data-tag', p.tags[0]);
      b.onclick = function () { toggle(p.tags[0]); };
      allWrap.appendChild(b);
    });

    // البحث
    input.addEventListener('input', function () {
      var q = norm(input.value);
      if (!q) { suggest.hidden = true; return; }
      var hits = [];
      PANTRY.forEach(function (p) {
        var hay = norm(p.t + ' ' + p.tags.join(' '));
        if (hay.indexOf(q) > -1) hits.push(p);
      });
      hits = hits.slice(0, 8);
      suggest.innerHTML = '';
      if (!hits.length) { suggest.hidden = true; return; }
      hits.forEach(function (p) {
        var b = el('button', '', p.t);
        b.type = 'button';
        b.onclick = function () {
          if (picked.indexOf(p.tags[0]) === -1) toggle(p.tags[0]);
          input.value = ''; suggest.hidden = true;
        };
        suggest.appendChild(b);
      });
      suggest.hidden = false;
    });
    document.addEventListener('click', function (e) {
      if (!e.target.closest('.pantry-search')) suggest.hidden = true;
    });
    document.getElementById('clearPicked').onclick = function () { picked = []; save(); render(); };
    render();
  }

  /* ---------- البحث ---------- */
  function initSearch() {
    var input = document.getElementById('searchInput');
    if (!input) return;
    var list = document.getElementById('searchResults');
    var count = document.getElementById('searchCount');
    var chips = document.getElementById('searchChips');
    var cuisine = '';
    var initial = new URLSearchParams(location.search).get('q') || '';
    if (initial) input.value = initial;

    function render() {
      // the pre-paint query filter is only there for the first paint: drop every copy of it here,
      // because app.js filters for real from this point on
      document.querySelectorAll('[id^="qfilter"]').forEach(function (n) { n.remove(); });
      var q = norm(input.value);
      // keep the url in step with the box, so clearing it drops ?q= instead of leaving a stale query
      try {
        var u = new URL(location.href), v = input.value.trim();
        if (v) u.searchParams.set('q', v); else u.searchParams.delete('q');
        if (u.href !== location.href) history.replaceState(null, '', u.href);
      } catch (e) {}
      if (!q && !cuisine && list.children.length === R.length) {
        count.textContent = 'عدد الوصفات: ' + list.children.length;
        paintFavs();
        return;
      }
      var out = R.filter(function (r) {
        if (cuisine && r.slug !== cuisine) return false;
        if (!q) return true;
        var hay = norm(r.t + ' ' + r.cname + ' ' + r.ings.map(ingText).join(' ') + ' ' + (r.tags || []).join(' '));
        return hay.indexOf(q) > -1;
      });
    list.innerHTML = '';
      count.textContent = out.length ? 'عدد الوصفات: ' + out.length : 'مفيش نتايج، جرّبي كلمة تانية';
      out.forEach(function (r) {
        var a = el('a', 'rcard');
        a.href = pageUrl(r);
        a.style.setProperty('--c', r.color);
        a.innerHTML = '<span class="rcard-emoji" aria-hidden="true">' + dishMark + '</span>' +
          '<span class="rcard-body"><b class="rcard-title">' + r.t + '</b>' +
          '<span class="rcard-meta"><span>⏱ ' + (r.ctime || r.time + ' دقيقة') + '</span>' + (r.crest ? '<span>' + r.crest + '</span>' : '') + '</span>' +
          '<span class="rcard-cuis">' + r.cname + '</span></span>';
        var wrap = el('div', 'rcard-wrap');
        wrap.setAttribute('data-id', r.id);
        var fav = el('button', 'fav-btn', '♡');
        fav.type = 'button';
        fav.setAttribute('data-fav', r.id);
        fav.setAttribute('aria-label', 'أضيفي للمفضلة');
        fav.setAttribute('aria-pressed', 'false');
        wrap.appendChild(a); wrap.appendChild(fav);
        list.appendChild(wrap);
      });
      paintFavs();
    }
    input.addEventListener('input', render);
    chips.addEventListener('click', function (e) {
      var b = e.target.closest('[data-c]'); if (!b) return;
      cuisine = b.getAttribute('data-c');
      chips.querySelectorAll('.chip-btn').forEach(function (x) { x.classList.toggle('active', x === b); x.setAttribute('aria-pressed', String(x === b)); });
      render();
    });
    render();
  }

  /* ---------- المفضلة ---------- */
  function initFavs() {
    var list = document.getElementById('favList');
    if (!list) return;
    favRefresh = renderFavList;   /* أي قلب بيتشال بيحدّث الصفحة على طول */
    renderFavList();
  }

  function renderFavList() {
    var list = document.getElementById('favList');
    if (!list) return;
    var ids = favs();
    var empty = document.getElementById('favEmpty');
    list.innerHTML = '';
    ids.forEach(function (id) {
      var r = byId[id]; if (!r) return;
      var a = el('a', 'rcard');
      a.href = pageUrl(r);
      a.style.setProperty('--c', r.color);
      a.innerHTML = '<span class="rcard-emoji" aria-hidden="true">' + dishMark + '</span>' +
        '<span class="rcard-body"><b class="rcard-title">' + r.t + '</b>' +
        '<span class="rcard-meta"><span>⏱ ' + (r.ctime || r.time + ' دقيقة') + '</span>' + (r.crest ? '<span>' + r.crest + '</span>' : '') + '</span>' +
        '<span class="rcard-cuis">' + r.cname + '</span></span>';
      var wrap = el('div', 'rcard-wrap');
      var fav = el('button', 'fav-btn', '♡');
      fav.type = 'button';
      fav.setAttribute('data-fav', r.id);
      fav.setAttribute('aria-label', 'أضيفي للمفضلة');
      fav.setAttribute('aria-pressed', 'false');
      wrap.appendChild(a); wrap.appendChild(fav);
      list.appendChild(wrap);
    });
    empty.hidden = ids.length > 0;
    paintFavs();
  }

  /* ---------- جدول الأسبوع ---------- */
  /* دور الطبق في الوجبة: الغدا والعشا محتاجين طبق أساسي، مش مقبلات ولا سناكس ولا مشروب ولا شوربة ولا حلو.
     الوصفات مفيهاش حقل للدور، فبنقراه من الوسوم اللي الكتالوج نفسه بيستخدمها. */
  var SIDE_TAGS = { 'مقبلات': 1, 'سناكس': 1, 'شوربة': 1, 'مشروبات': 1, 'مشروب': 1, 'عصير': 1,
                    'حلويات': 1, 'حلو': 1, 'كيك': 1, 'بسكويت': 1, 'تارت': 1, 'كاسات': 1,
                    'سلطة': 1, 'سلطات': 1, 'مخلل': 1, 'مخللات': 1, 'تسالي': 1, 'مقرمشات': 1,
                    'فشار': 1, 'جانبي': 1, 'أطباق جانبية': 1, 'صلصات': 1, 'صوص': 1,
                    'كنافة': 1, 'قطايف': 1, 'بسبوسة': 1, 'مهلبية': 1, 'شربات': 1, 'مربى': 1,
                    'مثلجات': 1, 'حلوى المولد': 1 };
  /* كمان من الاسم: «سلطة بلدي» مش عليها وسم سلطة في الكتالوج، فالاسم هو الدليل */
  var SIDE_TITLE = ['سلطه', 'سلطات', 'شوربه', 'فتوش', 'تبوله', 'بابا غنوج', 'حمص', 'مخلل', 'طرشي',
                    'عصير', 'مشروب', 'كيك', 'بسكويت', 'كنافه', 'قطايف', 'بسبوسه', 'مهلبيه', 'حلوى',
                    'مربى', 'فشار', 'تسالي'];
  function isMainCourse(r) {
    var t = (r && r.tags) || [], i;
    for (i = 0; i < t.length; i++) if (SIDE_TAGS[t[i]]) return false;
    var title = norm(r && r.t).replace(/^ال/, '');
    for (i = 0; i < SIDE_TITLE.length; i++) if (title.indexOf(SIDE_TITLE[i]) === 0) return false;
    return true;
  }

  function initPlanner() {
    var table = document.querySelector('.plan-table');
    if (!table) return;
    var KEY = 'nakel_plan';
    var plan = LS.get(KEY, {});
    var inputs = table.querySelectorAll('input[data-day]');
    inputs.forEach(function (inp) {
      var k = inp.getAttribute('data-day') + '|' + inp.getAttribute('data-meal');
      if (plan[k]) inp.value = plan[k];
      inp.addEventListener('input', function () {
        plan[k] = inp.value;
        var saved = LS.set(KEY, plan);
        var s = document.getElementById('planSaved');
        s.textContent = saved ? 'اتحفظ ✓' : 'المتصفح ما سمحش بالحفظ. اللي كتبتيه لسه ظاهر هنا.';
        clearTimeout(s._t);
        if (saved) s._t = setTimeout(function () { s.textContent = 'بيتحفظ تلقائي على تليفونك'; }, 1500);
      });
    });
    document.getElementById('planPrint').onclick = function () { window.print(); };
    document.getElementById('planClear').onclick = function () {
      if (!confirm('تمسح الجدول كله؟')) return;
      if (!LS.set(KEY, {})) { toast('المتصفح ما سمحش بمسح الجدول المحفوظ.'); return; }
      plan = {}; inputs.forEach(function (i) { i.value = ''; });
      toast('الجدول اتمسح');
    };
    document.getElementById('planFill').onclick = function () {
      var empty = [];
      inputs.forEach(function (inp) { if (!inp.value.trim()) empty.push(inp); });
      if (!empty.length) {
        toast('الجدول مليان — امسحي الخانة اللي عايزة تغيّريها.');
        return;
      }
      var all = window.RECIPES || [];
      /* الغدا والعشا: طبق أساسي بس. الفطار بيسيب الحلو (بان كيك، وافل) لأنه فطار عادي. */
      function pool(tag, mainOnly) {
        return all.filter(function (r) {
          return (!mainOnly || isMainCourse(r)) && (r.tags || []).indexOf(tag) > -1;
        }).map(function (r) { return r.t; });
      }
      function shuffled(list) {
        var a = list.slice();
        for (var i = a.length - 1; i > 0; i--) {
          var j = Math.floor(Math.random() * (i + 1)), tmp = a[i]; a[i] = a[j]; a[j] = tmp;
        }
        return a;
      }
      // order only decides which dish wins a tie: the assignment is still a maximum matching
      var pools = { 'فطار': shuffled(pool('فطار')), 'غدا': shuffled(pool('غدا', true)), 'عشا': shuffled(pool('عشاء', true).concat(pool('عشا', true))) };
      var used = {};
      inputs.forEach(function (inp) { if (inp.value.trim()) used[inp.value.trim()] = 1; });
      var slots = empty.map(function (inp) { return { meal: inp.getAttribute('data-meal') }; });
      var picks = window.PlanAllocate(slots, pools, used);
      var missed = 0;
      empty.forEach(function (inp, i) {
        var t = picks[i];
        if (!t) { missed++; return; }
        inp.value = t;
        plan[inp.getAttribute('data-day') + '|' + inp.getAttribute('data-meal')] = t;
      });
      var saved = LS.set(KEY, plan);
      if (missed) {
        toast('امتلا اللي عندنا اقتراحات ليه. الخانات الفاضية ملهاش اقتراح مناسب للوجبة دي — امليها بنفسك.');
        return;
      }
      toast(saved ? 'امتلا اللي فاضي واتحفظ' : 'الاقتراحات ظهرت، بس المتصفح ما سمحش بالحفظ.');
    };
  }


  /* ---------- وضع الطبخ خطوة بخطوة ---------- */
  function initCook() {
    var list = document.querySelector('.steps');
    if (!list || !list.children.length) return;
    var steps = [].slice.call(list.children);
    if (steps.length < 2) return;
    var head = document.querySelector('#steps h2');
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'btn btn-primary cook-start';
    btn.textContent = 'ابدأ الطبخ خطوة بخطوة';
    btn.style.margin = '0 0 12px';
    if (head && head.parentNode) head.parentNode.insertBefore(btn, head.nextSibling);
    else list.parentNode.insertBefore(btn, list);

    var ov = document.createElement('div');
    ov.className = 'cook-ov';
    ov.setAttribute('role', 'dialog');
    ov.setAttribute('aria-modal', 'true');
    ov.setAttribute('aria-label', 'وضع الطبخ');
    ov.innerHTML = '<div class="cook-in"><div class="cook-top"><span class="cook-count"></span>' +
      '<button type="button" class="cook-x" aria-label="إغلاق">X</button></div>' +
      '<div class="cook-bar"><i></i></div>' +
      '<p class="cook-txt"></p>' +
      '<div class="cook-timer" hidden><b>00:00</b><button type="button" class="cook-t-start">ابدأ المؤقت</button></div>' +
      '<div class="cook-nav"><button type="button" class="cook-prev">السابق</button>' +
      '<button type="button" class="cook-next">التالي</button></div></div>';
    document.body.appendChild(ov);

    var st = document.createElement('style');
    st.textContent = '.cook-ov{position:fixed;inset:0;z-index:200;background:#FFF7EC;display:none;overflow:auto;padding:20px 16px 28px}' +
      '.cook-ov.on{display:block}' +
      '.cook-in{max-width:640px;margin:0 auto}' +
      '.cook-top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:10px}' +
      '.cook-count{font-weight:800;color:#A9301C;font-size:.95rem}' +
      '.cook-x{border:0;background:#F3E3CF;border-radius:50%;width:40px;height:40px;font-size:15px;font-weight:800;cursor:pointer}' +
      '.cook-bar{height:8px;border-radius:99px;background:#F0E0CC;overflow:hidden;margin-bottom:22px}' +
      '.cook-bar i{display:block;height:100%;background:linear-gradient(90deg,#D7442B,#F2B441);transition:width .3s}' +
      '.cook-txt{font-size:1.55rem;line-height:1.85;font-weight:700;color:#2B2118;margin:0 0 22px;min-height:40vh}' +
      '.cook-timer{display:flex;align-items:center;gap:12px;margin-bottom:18px}' +
      '.cook-timer b{font-size:1.6rem;color:#5B7A3A}' +
      '.cook-timer button{border:2px solid #5B7A3A;background:#fff;color:#33471F;border-radius:14px;padding:10px 14px;font:inherit;font-weight:800;cursor:pointer}' +
      '.cook-nav{display:flex;gap:10px;position:sticky;bottom:12px}' +
      '.cook-nav button{flex:1;border:0;border-radius:16px;padding:16px;font:inherit;font-weight:800;font-size:1rem;cursor:pointer}' +
      '.cook-prev{background:#fff;border:2px solid #EBD9C2;color:#2B2118}' +
      '.cook-next{background:#D7442B;color:#fff}' +
      '.cook-nav button[disabled]{opacity:.45}' +
      '@media(prefers-reduced-motion:reduce){.cook-bar i{transition:none}}';
    document.head.appendChild(st);

    var i = 0, tId = null, left = 0;
    var count = ov.querySelector('.cook-count'), fill = ov.querySelector('.cook-bar i'),
        txt = ov.querySelector('.cook-txt'), timer = ov.querySelector('.cook-timer'),
        tNum = timer.querySelector('b'), tBtn = timer.querySelector('.cook-t-start'),
        prev = ov.querySelector('.cook-prev'), next = ov.querySelector('.cook-next');

    function stopTimer() { if (tId) { clearInterval(tId); tId = null; } }
    function fmt(s) { var m = Math.floor(s / 60), x = s % 60; return (m < 10 ? '0' : '') + m + ':' + (x < 10 ? '0' : '') + x; }
    function minutesOf(t) {
      var m = t.match(/(\d+)\s*(?:لـ\s*)?(دقيقة|دقايق|دقائق)/);
      if (m) return parseInt(m[1], 10) * 60;
      m = t.match(/(\d+)\s*(ساعة|ساعات)/);
      if (m) return parseInt(m[1], 10) * 3600;
      return 0;
    }
    function paint() {
      stopTimer();
      var el = steps[i];
      txt.textContent = el.textContent.trim();
      count.textContent = 'خطوة ' + (i + 1) + ' من ' + steps.length;
      fill.style.width = ((i + 1) / steps.length * 100) + '%';
      prev.disabled = i === 0;
      next.textContent = i === steps.length - 1 ? 'خلصت' : 'التالي';
      var secs = minutesOf(txt.textContent);
      if (secs) { left = secs; timer.hidden = false; tNum.textContent = fmt(left); tBtn.textContent = 'ابدأ المؤقت'; }
      else { timer.hidden = true; }
      ov.scrollTop = 0;
    }
    function open() { ov.classList.add('on'); document.body.style.overflow = 'hidden'; i = 0; paint(); }
    function close() { stopTimer(); ov.classList.remove('on'); document.body.style.overflow = ''; }

    btn.addEventListener('click', open);
    ov.querySelector('.cook-x').addEventListener('click', close);
    prev.addEventListener('click', function () { if (i > 0) { i--; paint(); } });
    next.addEventListener('click', function () {
      if (i < steps.length - 1) { i++; paint(); } else { close(); }
    });
    tBtn.addEventListener('click', function () {
      if (tId) { stopTimer(); tBtn.textContent = 'ابدأ المؤقت'; return; }
      tBtn.textContent = 'إيقاف';
      tId = setInterval(function () {
        left--; tNum.textContent = fmt(Math.max(0, left));
        if (left <= 0) { stopTimer(); tBtn.textContent = 'خلص الوقت'; }
      }, 1000);
    });
    document.addEventListener('keydown', function (e) {
      if (!ov.classList.contains('on')) return;
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowLeft' && i < steps.length - 1) { i++; paint(); }
      if (e.key === 'ArrowRight' && i > 0) { i--; paint(); }
    });
    if (new URLSearchParams(location.search).get('cook') === '1') open();
  }

  /* ---------- تشغيل ---------- */
  document.addEventListener('DOMContentLoaded', function () {
    paintToday();
    fillDaily();
    paintFavs();
    initPantry();
    initSearch();
    initFavs();
    initPlanner();
    initCook();
  });
})();
