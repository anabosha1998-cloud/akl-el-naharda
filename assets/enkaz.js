/* مطبخ الإنقاذ — من اللي في المطبخ لدكان واحد، في شاشة واحدة.
 * كل الحساب جوّه الصفحة من data.js. مفيش نداء نت، ومفيش خطوة «التالي». */
(function () {
  'use strict';
  var R = window.RECIPES || [], P = window.PANTRY || [], S = window.SUBS || [];
  /* أساسيات أي مطبخ مصري: مش بنعدّها ناقصة، ومش بنقول لحد «ناقصك خل».
     لو مكوّن منها هو نفسه هوية الطبق (دقيق في الكيك مثلاً) بيرجع مكوّن عادي. */
  var STAPLES = { salt: 1, oil: 1, 'olive-oil': 1, water: 1, ice: 1, blackpepper: 1, whitepepper: 1,
    vinegar: 1, sugar: 1, cumin: 1, chili: 1, spice: 1, flour: 1, cornstarch: 1, bakingpowder: 1,
    bakingsoda: 1, garlic: 1, stock: 1, allspice: 1, bayleaf: 1, corianderpowder: 1, paprika: 1,
    turmeric: 1, cinnamon: 1, cardamom: 1, nutmeg: 1, sesame: 1, coriander: 1, parsley: 1 };
  var HEAVY = { beef: 1, lamb: 1, shrimp: 1, duck: 1, pigeon: 1, trotters: 1, crab: 1, quail: 1, goose: 1, rabbit: 1, steak: 1, calamari: 1, herring: 1, heart: 1, kidney: 1, spleen: 1 };
  var EGY = { 'مصري': 1, 'حلو مصري': 1, 'أكلات تراثية': 1 };
  var SWEET = 'حلو مصري', SNACK = 'سناكس';
  /* أطباق جانبية أو مشروبات: مش إجابة على «هناكل إيه» إلا لو الطلب خفيف */
  var SIDE_TAGS = { 'سلطة': 1, 'مقبلات': 1, 'غميس': 1, 'مخلل': 1, 'مشروب': 1, 'مشروبات': 1, 'عصير': 1, 'طرشي': 1, 'مونة': 1 };
  var SIDE_IDS = { 'batates-muhamara-mat3am': 1, 'shibsi-bayti': 1, 'roz-moammar': 1, 'roz-belsheareya': 1,
    'salata-baladi': 1, 'daqqa-tahini': 1, 'duqqa': 1, 'basela-bel-gazar': 1, 'fasolia-khadra': 1,
    'fasolia-bayda': 1, 'batates-fil-forn': 1, 'eggplant-khal-w-toum': 1,
    'torshi-baladi': 1, 'thoumiya': 1, 'salata-tahina': 1 };

  /* كلمات مش موجودة في قايمة المكوّنات زي ما هي */
  var ALIAS = {
    'دجاج': 'chicken', 'فرخة': 'chicken', 'لحم': 'beef', 'مفروم': 'minced', 'مفرومة': 'minced', 'فلفل': 'pepper',
    'توم': 'garlic', 'تومه': 'garlic', 'تومة': 'garlic', 'الثوم': 'garlic',
    'رز': 'rice', 'معكرونة': 'pasta', 'خبز': 'bread', 'حليب': 'milk', 'جبن': 'cheese', 'قشطة': 'cream',
    'بتنجان': 'eggplant', 'باذنجانه': 'eggplant', 'شطة': 'chili', 'شطه': 'chili', 'فلفل حامي': 'chili',
    'مياه': 'water', 'مية': 'water', 'ميه': 'water', 'مرقة': 'stock', 'شوربة': 'stock', 'مرقه': 'stock',
    'جلاش': 'reqaq', 'رقاق': 'reqaq', 'مكسرات': 'nuts', 'لوز': 'nuts', 'بندق': 'nuts',
    'لوبيا': 'greenbeans', 'باميه': 'okra', 'كوسه': 'zucchini', 'جزر': 'carrot',
    'سمن': 'ghee', 'سمنة': 'ghee', 'زيت زيتون': 'olive-oil', 'زيتون': 'olives',
    'بصلتين': 'onion', 'طماطمات': 'tomato', 'بيضتين': 'eggs', 'بصلة': 'onion', 'طماطمية': 'tomato',
    'بطاطا': 'potato', 'بطاطة': 'potato', 'كريمه': 'cream', 'زبادي': 'yogurt', 'روب': 'yogurt',
    'شكولاتة': 'chocolate', 'نوتيلا': 'chocolate', 'جوز الهند': 'coconut', 'عسل اسود': 'molasses',
    'توابل': 'spice', 'بهار': 'spice', 'بهارات': 'spice', 'توابل مطحونة': 'spice', 'توابل مطحونه': 'spice',
    'سبع بهارات': 'allspice', 'سمكة': 'fish', 'سمكه': 'fish', 'روبيان': 'shrimp', 'قريدس': 'shrimp',
    'كبد': 'liver', 'كبده': 'liver', 'اسبانخ': 'spinach', 'سبانخ': 'spinach', 'فلفل حراق': 'chili',
    'عيش فينو': 'bread', 'خبز فينو': 'bread', 'زيت ذرة': 'oil', 'سمنة بلدي': 'ghee',
    'مرقة دجاج': 'stock', 'مرقة فراخ': 'stock', 'ماجي': 'stock', 'مكعب مرقة': 'stock'
  };

  /* ---------- نص ---------- */
  function norm(s) {
    return String(s || '').replace(/[\u064B-\u0652\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه')
      .replace(/[ؤئ]/g, 'ء').replace(/\s+/g, ' ').trim().toLowerCase();
  }

  /* ---------- فهارس ---------- */
  /* «الأشيع» مش إحساس، ده تلات إشارات محسوبة:
     1) أطباق الموقع اللي هو نفسه حاططها في «أطباق بنحبها» في index.html (ستة أطباق).
     2) كام وصفة تانية في الكتالوج بتشترك معاها في نفس المكوّن الأساسي (أول مكوّن).
     3) طول قايمة المكوّنات: الأقصر أسهل وأشيع.
     والترتيب: الأقل ناقص الأول، وبعدها الأشيع، وبعدها النتيجة. */
  var FEATURED = { koshari: 1, molokhia: 1, bolognese: 1, 'shish-tawook': 1, dolma: 1, 'fatta-lahma': 1 };
  var mainCount = {}, titleOf = {}, dishByTitle = {};
  (window.RECIPES || []).forEach(function (r) { titleOf[r.id] = norm(r.t); dishByTitle[norm(r.t)] = r.id; });
  (window.RECIPES || []).forEach(function (r) { var k = r.ingTags[0]; if (k) mainCount[k] = (mainCount[k] || 0) + 1; });
  var EVERYDAY = { 'بيتي': 1, 'شعبي': 1, 'غدا': 1, 'فطار': 1, 'عشاء': 1, 'سريع': 1, 'رخيص': 1, 'بيت': 1 };
  var OCCASION = { 'تراثي': 1, 'عيد': 1, 'رمضان': 1, 'عزومة': 1, 'مونة': 1, 'فاخر': 1 };
  function ordinariness(r, need) {
    var base = mainCount[r.ingTags[0]] || 1, i, s2 = 0;
    for (i = 0; i < r.tags.length; i++) {
      if (EVERYDAY[r.tags[i]]) s2 += 4;
      if (OCCASION[r.tags[i]]) s2 -= 2;
    }
    return (FEATURED[r.id] ? 30 : 0) + Math.log(1 + base) * 6 + Math.max(0, 9 - need.length) * 1.2 + s2;
  }

  /* حلو أو مشروب: مش إجابة على «عندي كده هناكل إيه» إلا لو الطلب نفسه حلو */
  var SWEET_TAGS = { 'حلويات': 1, 'حلو': 1, 'كيك': 1, 'بسكويت': 1, 'تارت': 1, 'كاسات': 1, 'مشروبات': 1, 'مشروب': 1, 'عصير': 1 };
  function isSweetDish(r) {
    if (r.cname === SWEET) return 1;
    for (var i = 0; i < r.tags.length; i++) if (SWEET_TAGS[r.tags[i]]) return 1;
    return 0;
  }

  var labelOf = {}, keys = [];
  P.forEach(function (p) {
    p.tags.forEach(function (t) {
      if (!labelOf[t]) labelOf[t] = p.t;
      if (keys.indexOf(norm(p.t)) < 0) keys.push(norm(p.t));
    });
  });
  Object.keys(ALIAS).forEach(function (k) { if (keys.indexOf(norm(k)) < 0) keys.push(norm(k)); });
  P.forEach(function (p) { p.tags.forEach(function (t) { var k = norm(t); if (keys.indexOf(k) < 0) keys.push(k); }); });
  var tagOfKey = {};
  P.forEach(function (p) { p.tags.forEach(function (t) { if (!tagOfKey[norm(p.t)]) tagOfKey[norm(p.t)] = t; if (!tagOfKey[norm(t)]) tagOfKey[norm(t)] = t; }); });
  Object.keys(ALIAS).forEach(function (k) { tagOfKey[norm(k)] = ALIAS[k]; });
  function label(tag) { return labelOf[tag] || tag; }

  function matchWord(w) {
    if (!w || w.length < 2) return null;
    /* «رز ولبن» = رز + لبن: الواو بتلزق في الكلمة اللي بعدها، و«ال» برضه */
    var cands = [w];
    if (w.length > 2 && w.charAt(0) === 'و') cands.push(w.slice(1));
    if (w.length > 3 && w.slice(0, 2) === 'ال') cands.push(w.slice(2));
    if (w.length > 4 && w.slice(0, 3) === 'وال') cands.push(w.slice(3));
    var i, c;
    /* ١) الحرفي والمرادفات الصريحة بس — مفيش تخمين */
    for (c = 0; c < cands.length; c++) if (tagOfKey[cands[c]]) return tagOfKey[cands[c]];
    /* ٢) المكتوب بادئة لاسم أطول، وبس لو اللي زيادة كلمة لوحدها، والكلمة ٣ حروف أو أكتر،
       وفيه مفتاح واحد بس بيطابق. لو فيه أكتر من احتمال، مفيش مطابقة — تروح «مش عارفين».
       مفيش مسافة حرف ولا تبديل حروف: «كبسة» مش كبدة، «كشري» مش كاري، «اللي» مش ليمون. */
    for (c = 0; c < cands.length; c++) {
      var cand = cands[c];
      if (cand.length < 3) continue;
      var tags = {}, n = 0, k;
      for (i = 0; i < keys.length; i++) {
        k = keys[i];
        if (k.length > cand.length && k.indexOf(cand) === 0 && k.charAt(cand.length) === ' ') {
          if (!tags[tagOfKey[k]]) { tags[tagOfKey[k]] = 1; n++; }
        }
      }
      if (n === 1) return Object.keys(tags)[0];
    }
    return null;
  }

  var NEG = { 'من': 1, 'غير': 1, 'بدون': 1, 'بلا': 1, 'ماعدا': 1, 'مش': 1 };
  /* ألفاظ عامة: مش مكوّن، ومش «مش عارفين» برضه */
  var GENERIC = { 'صوص': 1, 'الصوص': 1, 'صوصات': 1, 'حاجه': 1, 'حاجة': 1, 'اي': 1, 'أي': 1, 'كده': 1 };
  var SKIP = { 'جم': 1, 'جرام': 1, 'كيلو': 1, 'كوب': 1, 'كوبايه': 1, 'ملعقة': 1, 'ملعقه': 1, 'معلقه': 1, 'نص': 1, 'ربع': 1, 'شوية': 1, 'شويه': 1, 'عندي': 1, 'عندى': 1, 'معايا': 1, 'فيه': 1, 'في': 1, 'و': 1, 'او': 1, 'أو': 1, 'حبه': 1, 'حبة': 1, 'كيس': 1, 'علبة': 1, 'علبه': 1, 'لتر': 1, };

  function dishLookup(text) {
    var t = norm(text).replace(/^(عندي|عندى|معايا|عايز|عايزه|عايزة|عاوز|عاوزه|انا|أنا)\s+/, '')
      .replace(/[.،!?؟]+$/, '').trim();
    return dishByTitle[t] || null;
  }

  function parse(text) {
    var raw = String(text || '').split(/[\s،,+؛;\/\.\:\-]+/);
    var out = { tags: [], without: [], unknown: [], dish: null }, neg = false, i, w, tag;
    /* اللي كتبته اسم طبق عندنا؟ نروح للطبق نفسه، مش «مش عارفين» */
    out.dish = dishLookup(text);
    var words = [];
    for (i = 0; i < raw.length; i++) { w = norm(raw[i]); if (w) words.push(w); }
    for (i = 0; i < words.length; i++) {
      w = words[i];
      if (/^[0-9٠-٩]+$/.test(w) || SKIP[w]) continue;
      if (SENTENCE_WORDS[w] || SENTENCE_WORDS[w.replace(/^و/, '')]) continue;   /* كلام عن المزاج أو الوقت، مش مكوّن */
      if (GENERIC[w] || GENERIC[w.replace(/^و/, '')]) continue;   /* لفظ عام: مش مكوّن */
      if (NEG[w]) { neg = true; continue; }
      tag = null;
      if (i + 1 < words.length && !SKIP[words[i + 1]]) tag = matchWord(w + ' ' + words[i + 1]);
      if (!tag) tag = matchWord(w);
      if (!tag && (dishByTitle[w] || dishByTitle[w.replace(/^و/, '')])) { out.dish = dishByTitle[w] || dishByTitle[w.replace(/^و/, '')]; continue; }
      if (tag) {
        var list = neg ? out.without : out.tags;
        if (list.indexOf(tag) < 0) list.push(tag);
        if (neg && out.tags.indexOf(tag) > -1) out.tags.splice(out.tags.indexOf(tag), 1);
        if (!neg && out.without.indexOf(tag) > -1) out.without.splice(out.without.indexOf(tag), 1);
        neg = false;
      } else if (!neg) {
        var shown = String(raw[i] || w).trim();
        if (out.unknown.indexOf(shown) < 0) out.unknown.push(shown);
      }
    }
    return out;
  }

  /* ---------- البدائل ---------- */
  var subIdx = S.map(function (s) { return { s: s, keys: [norm(s.q)].concat((s.tags || []).map(norm)) }; });
  function subFor(tag) {
    var l = norm(label(tag)), t = norm(tag), i, j;
    for (i = 0; i < subIdx.length; i++) {
      for (j = 0; j < subIdx[i].keys.length; j++) {
        var k = subIdx[i].keys[j];
        /* مطابقة كاملة بس: «بيض» مش «عسل أبيض»، و«سكر» مش «سكر بني»، و«لبن» مش «لبن رايب».
           المطابقة الجزئية كانت بترجّع بديل مكوّن تاني وتقول نصيحة غلط. */
        if (k === l || k === t) return subIdx[i].s.a;
      }
    }
    return '';
  }
  function firstSentence(s, max) {
    s = String(s || '');
    var cut = s.split(/\.\s/)[0];
    if (cut.length > max) cut = cut.slice(0, max - 1).replace(/[\s،]+$/, '') + '…';
    return cut;
  }

  /* ---------- الإعدادات ---------- */
  var TIMES = [{ id: 't15', max: 15, label: '١٥ دقيقة' }, { id: 't30', max: 30, label: 'نص ساعة' }, { id: 't60', max: 60, label: 'ساعة' }, { id: 'tany', max: 9999, label: 'مش مستعجل' }];
  var MOODS = [
    { id: 'warm', label: 'دافي ومشبع', tags: ['غدا', 'بيتي', 'شوربة', 'في الفرن', 'فرن', 'لحوم', 'فراخ', 'لحمة'] },
    { id: 'light', label: 'خفيف', tags: ['سلطة', 'سريع', 'فطار', 'مقبلات', 'خضار', 'نباتي'] },
    { id: 'sweet', label: 'حلو', tags: ['حلويات', 'حلو', 'مخبوزات', 'كيك', 'بسكويت'] },
    { id: 'spicy', label: 'حار', tags: ['مشويات', 'مقلي'], ings: ['chili', 'paprika'] },
    { id: 'any', label: 'مش فارقة', tags: [] }
  ];
  var BUDGETS = [{ id: 'cheap', label: 'على قد الإيد' }, { id: 'mid', label: 'عادي' }, { id: 'rich', label: 'فاخر' }];
  /* المطابخ: الشامي عندنا هو القسم اللبناني، والمصري بيضم التراثي والحلو المصري */
  var CUISINES = [
    { id: 'egy', label: 'مصري', names: ['مصري', 'أكلات تراثية', 'حلو مصري'] },
    { id: 'saudi', label: 'سعودي', names: ['سعودي'] },
    { id: 'iraqi', label: 'عراقي', names: ['عراقي'] },
    { id: 'shami', label: 'شامي', names: ['لبناني'] },
    { id: 'any', label: 'أي حاجة', names: null }
  ];
  function cuisineOf(id) { return byId(CUISINES, id); }
  function inCuisine(r, id) {
    var c = cuisineOf(id);
    return !c.names || c.names.indexOf(r.cname) > -1;
  }

  /* مفيش اختيارات: الوقت والمزاج والميزانية بيتقروا من الكلام نفسه */
  var INFER = [
    { k: ['سريع', 'بسرعه', 'مستعجل', 'على السريع', 'نص ساعه', 'نص ساعة', '20 دقيقه', '20 دقيقة', 'مفيش وقت', 'جعان', 'جعانه'], set: { time: 't30' } },
    { k: ['مش مستعجل', 'براحتي', 'عندي وقت', 'فاضي', 'فاضيه', 'مش ورايا حاجه'], set: { time: 'tany' } },
    { k: ['خفيف', 'ساقع', 'ساقعه', 'سقعه', 'ساقعين', 'سلطه', 'صحي', 'دايت'], set: { mood: 'light' } },
    { k: ['دافي', 'دافئ', 'مشبع', 'سخن', 'سخنه'], set: { mood: 'warm' } },
    { k: ['حلو', 'حلوه', 'تحليه', 'ديسير', 'حلويات'], set: { mood: 'sweet' } },
    { k: ['حار', 'حارق', 'حراق'], set: { mood: 'spicy' } },
    { k: ['على قد الايد', 'رخيص', 'مش معايا', 'ميزانيه', 'اقتصادي', 'قليل'], set: { budget: 'cheap' } },
    { k: ['فاخر', 'عزومه', 'مناسبه', 'ضيوف'], set: { budget: 'rich' } }
  ];
  var SENTENCE_WORDS = {};
  INFER.forEach(function (r) { r.k.forEach(function (w) { SENTENCE_WORDS[norm(w)] = 1; }); });
  ['عايز', 'عايزه', 'عاوز', 'عاوزه', 'حابه', 'حابب', 'نفسي', 'محتاج', 'محتاجه', 'عندي', 'معايا', 'ايه', 'حاجه',
   'حاجة', 'ياريت', 'ممكن', 'اعمل', 'اعملي', 'مش', 'ورايا', 'خلاص', 'كمان', 'بس', 'النهارده', 'النهاردة', 'دلوقتي',
   'عايزة', 'حلوة', 'حلو', 'سريعة', 'سريعه', 'ساقع', 'ساقعة', 'ساقعه', 'دافية', 'دافيه'].forEach(function (w) { SENTENCE_WORDS[norm(w)] = 1; });

  function infer(text) {
    var n = norm(text), out = { time: 'tany', mood: 'any', budget: 'mid' }, i, j, k;
    for (i = 0; i < INFER.length; i++) {
      for (j = 0; j < INFER[i].k.length; j++) {
        if (n.indexOf(norm(INFER[i].k[j])) > -1) {
          for (k in INFER[i].set) if (Object.prototype.hasOwnProperty.call(INFER[i].set, k)) out[k] = INFER[i].set[k];
          break;
        }
      }
    }
    return out;
  }

  function byId(a, id) { for (var i = 0; i < a.length; i++) if (a[i].id === id) return a[i]; return a[0]; }
  function dayNo() { return Math.floor(Date.now() / 864e5); }
  function hash(s) { var h = 0, i; for (i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 997; return h; }

  /* ---------- الحساب ---------- */
  var state = { text: '', tags: [], without: [], unknown: [], time: 'tany', mood: 'any', budget: 'mid', cuisine: 'any', skip: [] };

  function evaluate(r, st) {
    var main = [], mainSet = {}, need = [], have = [], missingMain = [], missingSup = [], bad = [], i, t;
    for (i = 0; i < r.ingTags.length && main.length < 3; i++) { main.push(r.ingTags[i]); mainSet[r.ingTags[i]] = 1; }
    for (i = 0; i < r.ingTags.length; i++) {
      t = r.ingTags[i];
      if (STAPLES[t] && !mainSet[t]) continue;   /* أساسي في المطبخ ومش هوية الطبق: مش بنحاسبه */
      need.push(t);
    }
    for (i = 0; i < need.length; i++) {
      t = need[i];
      if (st.tags.indexOf(t) > -1) have.push(t);
      else if (st.without.indexOf(t) > -1) bad.push(t);
      else if (mainSet[t]) missingMain.push(t);
      else missingSup.push(t);
    }
    var haveMain = 0, cent = 99;
    for (i = 0; i < have.length; i++) {
      if (mainSet[have[i]]) haveMain++;
      var at = r.ingTags.indexOf(have[i]);
      if (at > -1 && at < cent) cent = at;
    }
    var s = 0;
    if (st.tags.length) {
      s += haveMain * 9 - missingMain.length * 6.5;
      s += main.length ? (haveMain / main.length) * 14 : 0;
      s += have.length * 2 - missingSup.length * 1.2;
      if (!missingMain.length) s += 12;
    }
    if (bad.length) s -= 18 * bad.length;
    var T = byId(TIMES, st.time);
    if (T.max < 9999) {
      if (r.time <= T.max) s += 9 - (r.time / T.max) * 2;
      else s -= Math.min(30, (r.time - T.max) / 2.2);
    }
    var M = byId(MOODS, st.mood), hits = 0, j;
    if (M.tags.length) {
      for (j = 0; j < M.tags.length; j++) if (r.tags.indexOf(M.tags[j]) > -1) hits++;
      s += hits * 3.2;
    }
    if (M.ings) for (j = 0; j < M.ings.length; j++) if (r.ingTags.indexOf(M.ings[j]) > -1) s += 4;
    if (st.mood === 'sweet') { if (r.cname !== SWEET) s -= 70; }
    else if (r.cname === SWEET) s -= 34;
    if (st.mood !== 'sweet' && r.cname === SNACK) s -= (st.mood === 'light' ? 6 : 16);
    if (st.mood !== 'light') {
      if (SIDE_IDS[r.id]) s -= 11;
      for (j = 0; j < r.tags.length; j++) if (SIDE_TAGS[r.tags[j]]) { s -= 9; break; }
    }
    if (st.budget === 'cheap') {
      if (r.tags.indexOf('رخيص') > -1) s += 6;
      for (j = 0; j < need.length; j++) if (HEAVY[need[j]]) { s -= 5; break; }
    } else if (st.budget === 'rich') {
      for (j = 0; j < need.length; j++) if (HEAVY[need[j]]) { s += 5; break; }
      if (r.tags.indexOf('عزومة') > -1 || r.tags.indexOf('عيد') > -1) s += 4;
      if (r.tags.indexOf('رخيص') > -1) s -= 3;
    }
    if (EGY[r.cname]) s += 3;
    s += (hash(r.id + dayNo()) % 100) / 40;
    return { r: r, s: s, ord: ordinariness(r, need), cent: cent, sweet: isSweetDish(r), have: have, haveMain: haveMain, main: main, need: need,
             missingMain: missingMain, missingSup: missingSup, missing: missingMain.concat(missingSup), bad: bad };
  }

  function mix(st, over) {
    var o = { text: st.text, tags: st.tags, without: st.without, unknown: st.unknown, time: st.time, mood: st.mood, budget: st.budget, cuisine: st.cuisine, skip: st.skip };
    for (var k in over) if (Object.prototype.hasOwnProperty.call(over, k)) o[k] = over[k];
    return o;
  }
  function rank(st) {
    var out = [], i;
    for (i = 0; i < R.length; i++) {
      if (st.skip.indexOf(R[i].id) > -1) continue;
      out.push(evaluate(R[i], st));
    }
    out.sort(function (a, b) {
      return b.have.length - a.have.length                     /* يستخدم أكتر من اللي كتبته */
        || a.missingMain.length - b.missingMain.length
        || (st.mood === 'sweet' ? 0 : a.sweet - b.sweet)      /* حلو مش بيجاوب على مكوّن مش حلو */
        || a.cent - b.cent                                     /* مكوّنها هو أساس الطبق، مش حاجة جانبية */
        || a.missing.length - b.missing.length
        || b.ord - a.ord
        || b.s - a.s
        || a.r.time - b.r.time;
    });
    return out;
  }

  function isSide(r) {
    if (SIDE_IDS[r.id]) return true;
    for (var j = 0; j < r.tags.length; j++) if (SIDE_TAGS[r.tags[j]]) return true;
    return false;
  }
  function viable(x, st, gap, allowSide, relaxHead, relaxCuisine) {
    var T = byId(TIMES, st.time);
    gap = gap || 1;
    /* الطبق لازم يكون اسمه فيه حاجة من اللي عندها (أو، لمكوّن واحد، يبدأ بيه) */
    if (st.tags.length && !relaxHead) {
      var named = false, q;
      for (q = 0; q < st.tags.length; q++) {
        if (titleOf[x.r.id].indexOf(norm(label(st.tags[q]))) > -1) { named = true; break; }
      }
      if (!named && st.tags.length === 1 && x.r.ingTags[0] === st.tags[0]) named = true;
      if (!named) return false;
    }
    if (!allowSide && st.mood !== 'light' && (isSide(x.r) || x.r.cname === SNACK)) return false;
    if (st.tags.length) {
      if (x.haveMain === 0) return false;                        /* لازم يستخدم هوية الطبق */
      if (st.tags.length >= 2 && x.have.length < 2) return false; /* وعندها اتنين، يستخدم اتنين */
      if (x.missingMain.length > gap) return false;
    }
    if (!relaxCuisine && st.cuisine && st.cuisine !== 'any' && !inCuisine(x.r, st.cuisine)) return false;
    if (x.bad.length) return false;
    if (T.max < 9999 && x.r.time > T.max) return false;
    if (st.mood === 'sweet' && x.r.cname !== SWEET) return false;
    return true;
  }

  function unlocks(st) {
    var tally = {}, i, k, x, t;
    for (i = 0; i < R.length; i++) {
      x = evaluate(R[i], st);
      if (x.bad.length || !x.haveMain) continue;
      if (x.missingMain.length === 1) {
        t = x.missingMain[0];
        tally[t] = (tally[t] || 0) + 1;
      }
    }
    var out = [];
    for (t in tally) if (Object.prototype.hasOwnProperty.call(tally, t)) out.push({ tag: t, n: tally[t] });
    out.sort(function (a, b) { return b.n - a.n; });
    var T = byId(TIMES, st.time), timeGain = 0;
    if (T.max < 9999) {
      var wide = mix(st, { time: 'tany' });
      for (i = 0; i < R.length; i++) {
        x = evaluate(R[i], wide);
        if (!x.bad.length && x.haveMain && x.missingMain.length <= 1 && x.r.time > T.max && x.r.time <= 60) timeGain++;
      }
    }
    return { ings: out.slice(0, 2), timeGain: timeGain };
  }

  /* ---------- الكلام ---------- */
  function whyLine(x, st) {
    var T = byId(TIMES, st.time), M = byId(MOODS, st.mood), parts = [];
    if (st.tags.length) {
      if (x.missing.length === 0) parts.push('كل حاجة فيه عندك');
      else if (x.missing.length === 1) parts.push('ناقصك مكوّن واحد بس');
    } else parts.push('مش محتاج غير اللي في أي مطبخ');
    if (T.max < 9999) parts.push(x.r.time <= T.max ? 'وخلاص على ' + x.r.time + ' دقيقة' : 'بس واخد ' + x.r.time + ' دقيقة');
    if (M.tags.length && M.id !== 'any') {
      var hit = false, i;
      for (i = 0; i < M.tags.length; i++) if (x.r.tags.indexOf(M.tags[i]) > -1) hit = true;
      if (hit) parts.push('وجاي على مزاجك');
    }
    if (!parts.length) parts.push('بيستخدم اللي عندك، وناقصه شوية حاجات');
    return parts.join('، ') + '.';
  }

  /* ---------- الرسم ---------- */
  var $ = function (id) { return document.getElementById(id); };
  var out = null, live = null, input = null, chipsBox = null, sugBox = null, hintEl = null, countEl = null, tipEl = null, unkBox = null;
  var lastShown = null;

  function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function href(r) { return '../r/' + r.id + '/'; }

  function ring(have, need) {
    var pct = need ? Math.round(have / need * 100) : 100, c = 2 * Math.PI * 26;
    return '<div class="enk-ring' + (have === need ? ' full' : '') + '" aria-hidden="true">' +
      '<svg viewBox="0 0 64 64" width="64" height="64"><circle cx="32" cy="32" r="26" fill="none" stroke="rgba(43,33,24,.10)" stroke-width="7"/>' +
      '<circle class="arc" cx="32" cy="32" r="26" fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round" ' +
      'stroke-dasharray="' + c.toFixed(1) + '" stroke-dashoffset="' + (c - c * pct / 100).toFixed(1) + '" transform="rotate(-90 32 32)"/></svg>' +
      '</div>';
  }

  function missHtml(x) {
    if (!x.missing.length && !x.bad.length) return '<p class="enk-ok">✓ كل المكوّنات عندك</p>';
    var h = '';
    if (x.missing.length) {
      var first = x.missing[0], sub = subFor(first);
      h += '<p class="enk-miss"><span>ناقصك:</span> ' + x.missing.slice(0, 3).map(function (t) { return esc(label(t)); }).join('، ') + (x.missing.length > 3 ? ' وغيرها' : '') + '</p>';
      if (sub) h += '<p class="enk-altsub"><span>بديل ' + esc(label(first)) + ':</span> ' + esc(firstSentence(sub, 96)) + ' <a href="../badayel/">كل البدائل</a></p>';
      else h += '<p class="enk-altsub">لو ' + esc(label(first)) + ' مش موجود، <a href="../badayel/">شوفي بدايله</a>.</p>';
    }
    if (x.bad.length) h += '<p class="enk-miss warn"><span>فيه اللي مش عايزه:</span> ' + x.bad.map(function (t) { return esc(label(t)); }).join('، ') + '</p>';
    return h;
  }

  function heroCard(x, st, best, note) {
    var r = x.r;
    return '<article class="enk-card' + (best ? ' best' : '') + '" data-id="' + esc(r.id) + '">' +
      (best ? '<span class="enk-badge">ده اللي تعمليه دلوقتي</span>' : '') +
      '<div class="enk-top">' + (st.tags.length ? ring(x.have.length, x.need.length) : '<span class="enk-emoji" aria-hidden="true"><b>' + r.time + '</b><i>دقيقة</i></span>') +
      '<div class="enk-head"><h3><a href="' + href(r) + '">' + esc(r.t) + '</a></h3>' +
      '<p class="enk-meta">' + esc(r.cname) + ' · ⏱ ' + r.time + ' دقيقة · ' + esc(String(r.serves)) + ' أفراد · ' + esc(r.diff) + '</p>' +
      (st.tags.length ? '<p class="enk-match">عندك ' + x.have.length + ' من ' + x.need.length + ' مكوّنات</p>' : '') + '</div></div>' +
      '<p class="enk-why">' + esc(whyLine(x, st)) + '</p>' +
      (note ? '<p class="enk-note">' + esc(note) + '</p>' : '') +
      (x.have.length ? '<p class="enk-have"><span>عندك:</span> ' + x.have.slice(0, 4).map(function (t) { return esc(label(t)); }).join('، ') + (x.have.length > 4 ? ' وغيرها' : '') + '</p>' : '') +
      missHtml(x) +
      '<div class="enk-acts"><a class="btn btn-primary" href="' + href(r) + '">افتحي الوصفة</a>' +
      '<button class="btn btn-ghost" type="button" data-act="shuffle">مش عاجبني</button>' +
      '<button class="btn btn-ghost" type="button" data-act="share">شاركي</button></div>' +
      '</article>';
  }

  function altCard(x, st) {
    var r = x.r;
    return '<a class="enk-alt" href="' + href(r) + '"><b>' + esc(r.t) + '</b>' +
      '<span>' + r.time + ' دقيقة · ' + esc(r.cname) + '</span>' +
      '<i>' + (x.missing.length === 0 ? 'كله عندك' : 'ناقصك ' + x.missing.length + ': ' + x.missing.slice(0, 2).map(function (t) { return esc(label(t)); }).join('، ')) + '</i></a>';
  }

  function nearest(st, ranked) {
    for (var i = 0; i < ranked.length; i++) {
      if (!st.tags.length || ranked[i].haveMain > 0) return ranked[i];
    }
    return null;
  }
  function emptyHtml(st, ranked) {
    var near = nearest(st, ranked), bits = [], head = 'مفيش طبق مطابق للحاجات دي', why = '';
    /* كتبت كلام ومفيش ولا كلمة عرفناها: نقولها صريحة، ومنعرضش طبق مش من حاجاتها */
    if (!st.tags.length) {
      /* فرق بين «كلام مش معروف» و«كلام عام من غير مكوّن»: الاتنين مالهمش طبق، بس السبب مختلف */
      var hasUnk = st.unknown && st.unknown.length;
      return '<div class="enk-empty"><h3>' + (hasUnk ? 'مش عارفين حاجة من اللي كتبتيه' : 'مفيش مكوّن في اللي كتبتيه') + '</h3>' +
        '<p>' + (hasUnk
          ? 'الكلمات دي مش في القاموس اللي عندنا، فمش عارفين ندوّر بيها. جرّبي كلمة أبسط زي مكرونة، بيض، أو فراخ.'
          : 'اكتبي المكوّنات اللي عندك في البيت، زي مكرونة وبيض وطماطم.') + '</p>' +
        '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
    }
    var otherKitchen = '';
    if (st.cuisine && st.cuisine !== 'any') {
      head = 'مفيش ' + cuisineOf(st.cuisine).label + ' ينفع بالحاجات دي';
      var wide = rank(mix(st, { cuisine: 'any' }));
      var alt = nearest(st, wide);
      if (alt && !inCuisine(alt.r, st.cuisine)) { near = alt; otherKitchen = 'أقرب حاجة من مطبخ تاني:'; }
    }
    var noMatch = st.tags.length > 0 && !near;
    if (noMatch) {
      /* بنتكلم عن الاختيارات، مش عن الكتالوج: غياب الترشيح مش دليل إن المكوّن مش موجود */
      head = 'مفيش ترشيح مناسب للاختيارات دي';
      why = 'الاختيارات اللي مع بعضها هي اللي ضيّقت الدايرة: ' + st.tags.map(function (t) { return '«' + label(t) + '»'; }).join(' + ') +
        '. مش معناه إن المكوّن مش موجود في الوصفات.';
    } else {
      /* بنقول الشروط اللي واقفة في الطريق، ونقترح نلغي واحد منها بالتحديد */
      var trials = [];
      if (st.cuisine && st.cuisine !== 'any') trials.push({ what: 'المطبخ', st: mix(st, { cuisine: 'any' }) });
      if (st.mood !== 'any') trials.push({ what: 'المزاج', st: mix(st, { mood: 'any' }) });
      if (st.time !== 'tany') trials.push({ what: 'الوقت', st: mix(st, { time: 'tany' }) });
      if (st.budget !== 'mid') trials.push({ what: 'الميزانية', st: mix(st, { budget: 'mid' }) });
      for (var t = 0; t < trials.length; t++) {
        var r2 = rank(trials[t].st), c = 0;
        for (var j = 0; j < r2.length; j++) if (viable(r2[j], trials[t].st, 2)) c++;
        if (c) { bits.push('لو سيبتي ' + trials[t].what + ' مفتوح، يبقى عندك <b>' + c + '</b> طبق'); break; }
      }
      var u = unlocks(st);
      u.ings.forEach(function (o) { bits.push('ولو زوّدتي <b>' + esc(label(o.tag)) + '</b> يبقى عندك <b>' + o.n + '</b> طبق'); });
      if (u.timeGain) bits.push('ولو الوقت بقى <b>ساعة</b> يفتحلك <b>' + u.timeGain + '</b> طبق كمان');
      if (!bits.length) bits.push('جرّبي تشيلي شرط من الشروط، أو تكتبي مكوّن تاني');
    }
    /* لو مفيش اقتراحات فعلية، منعرضش عنوان بيوعد بقايمة فاضية */
    if (!bits.length) {
      return '<div class="enk-empty"><h3>مفيش ترشيح مناسب للاختيارات دي</h3>' +
        '<p>الاختيارات اللي مع بعضها مش لاقيين ليها طبق. جرّبي تشيلي واحدة منهم، أو اكتبي مكوّن تاني.</p>' +
        '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
    }
    return '<div class="enk-empty"><h3>' + esc(head) + '</h3>' +
      (why ? '<p>' + esc(why) + '</p>' : '<p>بس قريبين. أقرب حاجة محتاجة تعديل صغير:</p>') +
      '<ul>' + bits.map(function (b) { return '<li>' + b + '</li>'; }).join('') + '</ul>' +
      '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
  }

  function render() {
    if (!out) return;
    var ranked = rank(state), ok = [], i, gap = 1, headNote = '', cuisineNote = '';
    /* خانة فاضية: أول حاجة الزائر بيشوفها لازم تبقى طبق يومي من «أطباق بنحبها» اللي الموقع نفسه حاططها،
       مش حلوى مناسبة. الحلو بيبان بس لو هي طلبته. */
    if (!state.tags.length) {
      var ORDER = ['koshari', 'molokhia', 'bolognese', 'shish-tawook', 'dolma', 'fatta-lahma'];
      var feat = [], rest = [];
      for (i = 0; i < ranked.length; i++) {
        if (FEATURED[ranked[i].r.id] && !isSweetDish(ranked[i].r)) feat.push(ranked[i]); else rest.push(ranked[i]);
      }
      feat.sort(function (a, b) { return ORDER.indexOf(a.r.id) - ORDER.indexOf(b.r.id); });
      ranked = feat.concat(rest);
    }
    var maxGap = state.tags.length <= 2 ? 6 : 5;
    /* المطبخ اللي اختارته مش بنغيّره من ورا ضهرها: لو مفيش فيه حاجة، بنقولها في اللوحة */
    var cPasses = 1;
    find:
    for (var cp = 0; cp < cPasses; cp++) {
      var relaxC = cp === 1;
      for (var hp = 0; hp < 1; hp++) {
        var relax = hp === 1;
        for (gap = 1; gap <= maxGap; gap++) {
          ok = [];
          for (i = 0; i < ranked.length && ok.length < 6; i++) if (viable(ranked[i], state, gap, false, relax, relaxC)) ok.push(ranked[i]);
          if (ok.length) break;
        }
        if (!ok.length) {
          for (gap = 1; gap <= maxGap; gap++) {
            ok = [];
            for (i = 0; i < ranked.length && ok.length < 6; i++) if (viable(ranked[i], state, gap, true, relax, relaxC)) ok.push(ranked[i]);
            if (ok.length) break;
          }
        }
        if (ok.length) {
          if (relax) headNote = state.tags.length === 1
            ? 'مفيش طبق في الموقع اسمه فيه «' + label(state.tags[0]) + '»، فده أقرب طبق بيستخدمه.'
            : 'مفيش طبق اسمه فيه حاجة من اللي كتبتيها، فده أقرب طبق بيستخدمها.';
          if (relaxC) cuisineNote = 'مفيش ' + cuisineOf(state.cuisine).label + ' ينفع بالحاجات دي، فده أقرب حاجة من مطبخ تاني.';
          break find;
        }
      }
    }
    /* صندوق فاضي = أقرب حاجة عامة. لكن كلام من غير ولا مكوّن معروف = مفيش، بصراحة */
    if (String(state.text || '').trim() && !state.tags.length) ok = [];
    var dishHit = null;
    if (state.dish) { for (i = 0; i < ranked.length; i++) if (ranked[i].r.id === state.dish) { dishHit = ranked[i]; break; } }
    var html;
    if (dishHit) {
      html = heroCard(dishHit, state, true, 'كتبتي اسم طبق عندنا، فده هو.');
      if (countEl) countEl.textContent = '';
      if (tipEl) tipEl.textContent = '';
    } else if (!ok.length) {
      html = emptyHtml(state, ranked);
      if (countEl) countEl.textContent = '';
    } else {
      var hero = ok[0], alts = [], seen = {};
      seen[hero.r.id] = 1;
      for (i = 1; i < ok.length; i++) {
        if (ok[i].r.cname === hero.r.cname && alts.length) continue;
        alts.push(ok[i]);
        if (alts.length === 2) break;
      }
      var n = 0, ready = 0;
      for (i = 0; i < ranked.length; i++) {
        if (!viable(ranked[i], state, gap)) continue;
        n++;
        if (!ranked[i].missing.length) ready++;
      }
      var one = gap > 1 ? 'حاجتين' : 'مكوّن واحد';
      var readyTxt = ready === 1 ? 'طبق واحد جاهز' : ready + ' أطباق جاهزة';
      var nearTxt = (n - ready) === 1 ? 'طبق واحد ناقصه ' + one : (n - ready) === 2 ? 'طبقين ناقصهم ' + one : (n - ready) + ' أطباق ناقصة ' + one;
      var allTxt = n === 1 ? 'طبق واحد ناقصه ' + one : n === 2 ? 'طبقين ناقصهم ' + one : n + ' أطباق ناقصة ' + one;
      /* صندوق فاضي: سطر العدّاد مالوش معنى، فبنخفيه */
      if (countEl) countEl.textContent = String(state.text || '').trim() ? (ready ? readyTxt + (n - ready ? '، و' + nearTxt : '') : allTxt + ' بس') : '';
      html = heroCard(hero, state, true, [headNote, cuisineNote].filter(Boolean).join(' ')) +
        (alts.length ? '<h3 class="enk-alts-h">ولو مش عاجبك</h3><div class="enk-alts">' + alts.map(function (x) { return altCard(x, state); }).join('') + '</div>' : '');
    }
    out.innerHTML = html;
    out.classList.remove('swapping');
    if (tipEl) {
      tipEl.textContent = '';

      if (ok.length && state.time !== 'tany' && ok[0].missing.length > ok[0].have.length) {
        var wide = { tags: state.tags, without: state.without, time: 'tany', mood: state.mood, budget: state.budget, skip: state.skip };
        var better = 0;
        for (i = 0; i < ranked.length; i++) if (ranked[i].have.length > ok[0].have.length && viable(ranked[i], wide, 2)) better++;
        if (better) tipEl.textContent = 'مع الوقت ده أقرب حاجة ناقصها كتير. لو مدّيتي الوقت، فيه ' + better + ' طبق أقرب للي عندك.';
      }
    }
    lastShown = ok.length ? ok[0].r.t : '';
    announce(ok.length);
  }

  var annT = 0;
  function announce(n) {
    if (!live) return;
    clearTimeout(annT);
    annT = setTimeout(function () {
      live.textContent = n ? (n + ' طبق ينفع. الأول: ' + lastShown) : 'مفيش طبق جاهز بالحاجات دي، في اقتراحات تحت.';
    }, 500);
  }

  function swap(fn) {
    if (!out) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { fn(); return; }
    out.classList.add('swapping');
    setTimeout(function () { fn(); }, 150);
  }

  /* ---------- الشيبس ---------- */
  var COMMON = ['chicken', 'potato', 'onion', 'tomato', 'eggs', 'cheese', 'pasta', 'rice'];

  function drawChips() {
    if (!chipsBox) return;
    var h = '';
    state.tags.forEach(function (t) {
      h += '<button type="button" class="enk-chip" data-drop="' + esc(label(t)) + '" aria-label="شيل ' + esc(label(t)) + '">' + esc(label(t)) + '<i aria-hidden="true">×</i></button>';
    });
    state.without.forEach(function (t) {
      h += '<button type="button" class="enk-chip no" data-drop="' + esc(label(t)) + '" aria-label="شيل شرط من غير ' + esc(label(t)) + '">من غير ' + esc(label(t)) + '<i aria-hidden="true">×</i></button>';
    });
    chipsBox.innerHTML = h;
    chipsBox.hidden = !h;
    if (unkBox) {
      if (state.unknown.length) {
        unkBox.innerHTML = '<b>مش عارفين:</b> ' + state.unknown.map(function (w) { return '<span>' + esc(w.replace(/^و/, '')) + '</span>'; }).join(' ') +
          '<em>لو دي حاجة عندك فعلاً، اكتبيها لوحدها أو بكلمة تانية قريبة منها.</em>';
        unkBox.hidden = false;
      } else {
        unkBox.innerHTML = '';
        unkBox.hidden = true;
      }
    }
    if (sugBox) {
      /* مفيش قايمة مكوّنات جاهزة: اللي في المطبخ بيتكتب بالإيد */
    }
  }

  function commit(text, rerender) {
    state.text = text;
    var p = parse(text), inf = infer(text);
    state.tags = p.tags; state.without = p.without; state.unknown = p.unknown; state.dish = p.dish;
    state.time = inf.time; state.mood = inf.mood; state.budget = inf.budget;
    state.skip = [];
    drawChips();
    if (rerender !== false) render();
    save();
    syncUrl();
  }

  /* ---------- الحفظ واللينك ---------- */
  var LSKEY = 'nakel_enkaz_v1';
  function save() {
    try {
      localStorage.setItem(LSKEY, JSON.stringify({ t: state.text, c: state.cuisine }));
    } catch (e) {}
  }
  function load() {
    var v = null;
    try { v = JSON.parse(localStorage.getItem(LSKEY) || 'null'); } catch (e) {}
    if (v) { state.text = v.t || ''; state.cuisine = v.c || state.cuisine; }
  }
  function syncUrl() {
    try {
      var q = [];
      if (state.text.trim()) q.push('p=' + encodeURIComponent(state.text.trim()));
      if (state.cuisine !== 'any') q.push('c=' + state.cuisine);
      history.replaceState(null, '', location.pathname + (q.length ? '?' + q.join('&') : ''));
    } catch (e) {}
  }
  function fromUrl() {
    try {
      var q = location.search.replace(/^\?/, ''), o = {};
      if (!q) return false;
      q.split('&').forEach(function (kv) { var p = kv.split('='); o[p[0]] = decodeURIComponent(p[1] || ''); });
      if (!o.p && !o.c) return false;
      if (o.p) state.text = o.p;
      if (o.c && byId(CUISINES, o.c).id === o.c) state.cuisine = o.c;
      return true;
    } catch (e) { return false; }
  }

  function toast(msg) {
    var t = document.querySelector('.toast');
    if (!t) { t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(t._tm);
    t._tm = setTimeout(function () { t.classList.remove('show'); }, 2200);
  }

  /* ---------- الأحداث ---------- */
  function setDial(name, val) {
    state[name] = val;
    var box = document.querySelector('.enk-dial input[name="' + name + '"][value="' + val + '"]');
    if (box) box.checked = true;
    swap(render);
    save(); syncUrl();
  }

  function init() {
    out = $('enkOut'); live = $('enkLive'); input = $('enkInput');
    chipsBox = $('enkChips'); sugBox = $('enkSug'); hintEl = $('enkHint'); countEl = $('enkCount'); tipEl = $('enkTip'); unkBox = $('enkUnknown');
    if (!out || !input) return;
    var skel = $('enkSkel'); if (skel) skel.parentNode.removeChild(skel);

    if (!R.length) {
      out.innerHTML = '<div class="enk-empty"><h3>الوصفات مش موجودة دلوقتي</h3><p>مفيش نت، أو الصفحة لسه بتحمّل. جرّبي تاني بعد شوية، أو <a href="../nafsi/">افتحي «نفسي في إيه؟»</a>.</p><p><button class="btn btn-primary" type="button" onclick="location.reload()">جرّبي تاني</button></p></div>';
      return;
    }
    load();
    fromUrl();
    input.value = state.text;
    Array.prototype.forEach.call(document.querySelectorAll('.enk-dial input'), function (r) { r.checked = false; });
    ['cuisine'].forEach(function (n) {
      var el2 = document.querySelector('.enk-dial input[name="' + n + '"][value="' + state[n] + '"]');
      if (el2) el2.checked = true;
    });
    var p = parse(state.text), inf0 = infer(state.text);
    state.tags = p.tags; state.without = p.without; state.unknown = p.unknown;
    state.time = inf0.time; state.mood = inf0.mood; state.budget = inf0.budget;
    drawChips();
    render();

    var t = 0;
    input.addEventListener('input', function () {
      clearTimeout(t);
      t = setTimeout(function () { commit(input.value); }, 70);
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); commit(input.value); input.blur(); }
    });
    document.addEventListener('click', function (e) {
      var b = e.target.closest('[data-drop]');
      if (b) {
        var word = b.getAttribute('data-drop');
        var re = new RegExp('(^|[\\s،,])' + word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[\\s،,])', 'g');
        var next = input.value.replace(re, ' ').replace(/\s+/g, ' ').trim();
        input.value = next; commit(next);
        return;
      }
      var add = e.target.closest('[data-add]');
      if (add) {
        var tag = add.getAttribute('data-add');
        var txt = input.value.trim();
        input.value = (txt ? txt + ' ' : '') + label(tag);
        commit(input.value);
        return;
      }
      var act = e.target.closest('[data-act]');
      if (act) {
        var what = act.getAttribute('data-act');
        if (what === 'shuffle') {
          var cur = out.querySelector('.enk-card');
          if (cur) state.skip.push(cur.getAttribute('data-id'));
          swap(render);
        } else if (what === 'share') {
          var url = location.href, title = 'مطبخ الإنقاذ — ناكل إيه النهاردة';
          if (navigator.share) { navigator.share({ title: title, url: url }).catch(function () {}); }
          else if (navigator.clipboard) { navigator.clipboard.writeText(url).then(function () { toast('اتنسخ اللينك'); }, function () { toast('مش قادر أنسخ اللينك'); }); }
          else { toast('انسخي اللينك من فوق'); }
        }
      }
    });
    document.querySelectorAll('.enk-dial input').forEach(function (r) {
      r.addEventListener('change', function () { setDial(r.name, r.value); });
    });
    var clr = $('enkClear');
    if (clr) clr.addEventListener('click', function () { input.value = ''; commit(''); input.focus(); });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();

  /* للاختبار: بيفتح الحساب من غير واجهة */
  window.Enkaz = { parse: parse, evaluate: evaluate, rank: rank, viable: viable, state: state, label: label, unlocks: unlocks };
})();
