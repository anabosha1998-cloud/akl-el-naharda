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
  /* توابل ومنكهات: عمرها ما تختار الطبق لوحدها، ولا تختار طبق حلو من غير طلب حلو صريح */
  var SEASONING = { salt: 1, sugar: 1, vinegar: 1, cumin: 1, chili: 1, spice: 1, blackpepper: 1,
    whitepepper: 1, paprika: 1, turmeric: 1, cinnamon: 1, cardamom: 1, nutmeg: 1, bayleaf: 1,
    corianderpowder: 1, allspice: 1 };
  /* محتاجة مكوّن أساسي معاها: «مفرومة» لوحدها مش أكلة */
  var NEEDS_MAIN = { minced: 1, paste: 1 };
  /* مكوّنات مالحة أساسية: مايخسروش قدام طبق حلو لمجرد إن اسم الحلو فيه الكلمة.
     الحلو يكسب بس لو الكلمة نفسها حلوة، أو مفيش طبق مالح مطابق. */
  var SAVOURY = { bread: 1, rice: 1, pasta: 1, beef: 1, lamb: 1, chicken: 1, fish: 1, shrimp: 1,
    liver: 1, lentils: 1, fava: 1, eggplant: 1, zucchini: 1, potato: 1, okra: 1, spinach: 1,
    cabbage: 1, cauliflower: 1, onion: 1, tomato: 1, carrot: 1, pepper: 1, leek: 1, mushroom: 1,
    tuna: 1, minced: 1, turnip: 1, radish: 1, dill: 1, parsley: 1 };
  var SWEETISH = { cream: 1, sugar: 1, honey: 1, kunafa: 1, qatayef: 1, ghee: 1, nuts: 1,
    chocolate: 1, jam: 1, semolina: 1, coconut: 1, dates: 1, milk: 1 };
  /* «الطبق المصري المقصود»: اللي بيكتب مكوّن أساسي لوحده بيقصد الطبق اليومي اللي اسمه عليه،
     مش الطبق اللي اسمه أنضف مطابقة. الخريطة بتتطبق قبل الترتيب العام، والترتيب العام بيفضل شغال
     على أي مكوّن مش هنا. كل مدخل ليه سبب مكتوب، ومفيش مدخل بيتزوّد عشان حالة واحدة ساعات.
     - lentils ← مجدرة: العدس لوحده = مجدرة في البيت المصري، مش عدس بالجزر على طريقة فرنسية.
     - molokhia ← ملوخية خضراء بالتقلية: الملوخية اليومية، مش الملوخية بالأرانب ولا شلولو.
     - okra ← بامية بالصلصة واللحمة: البامية المصرية المعتادة، مش ويكة.
     - fava ← الفول المدمس على طريقة العربيات: الفول لوحده = فول مدمس (الصفحة foul-medammes).
     - bread ← فتة الباذنجان: العيش لوحده = فتة في البيت المصري، مش سلطة عيش ولا عيش حلو.
     - yogurt ← الزبادي البلدي: الزبادي لوحده = الزبادي البلدي، مش حلو اسمه فيه زبادي.
     - turnip ← اللفت المخلل: اللفت لوحده = مخلل لفت (الصفحة left-mekhalel).
     - liver ← الكبدة المقلية: الكبدة لوحدها = مقلية على الطريقة البيتي.
     - onion ← لحمة بالبصل صعيدية: البصل لوحده مش شوربة؛ دي أشهر أكلة مصرية اسمها على البصل.
     - tomato ← طماطم محشي: الطماطم لوحدها = محشي طماطم.
     - chicken ← صدور مشوية في الطاسة، beef ← لحمة بالبصل: اللحمة والفراخ لوحدهم = طبق بيتي بسيط.
     - zucchini ← صينية كوسة بالدجاج، pasta ← مكرونة كاتشو، rice ← أرز بالكبدة والقوانص،
       potato ← بطاطس بالزعتر: النشويات والخضار اليومية.
     - fish ← سمك موسى مقلي: السمك لوحده = مقلي بالبقسماط.
     - shrimp ← جمبري بانيه، tuna ← مكرونة التونة، spinach ← سبانخ باللحمة المفرومة، garlic ← الثومية،
       radish ← فتوش، leek ← مطبق، paste ← مسكوف، coriander ← بطاطا حرة، dill ← تمن باگلة،
       stock ← شوربة كوسة بالكريمة، flour ← العيش البلدي، mushroom ← ريزوتو،
       lemon ← عصير الليمون بالنعناع: الليمون لوحده = عصير ليمون بالنعناع، مش فيليه بلطي. pepper ← محشي فلفل، cauliflower ← القرنبيط المقلي،
       eggs ← بيض بالبسطرمة، cheese ← سمبوسك بالجبنة، eggplant ← سلطة الراهب.
     دي اللي الترتيب العام كان بيوصلها، ومثبتينها عشان متتحركش من غير قرار. */
  var PICK = {
    lentils: 'mujaddara', molokhia: 'molokhia', okra: 'bamia', fava: 'foul-medammes', turnip: 'left-mekhalel',
    liver: 'kebda-maqlia', onion: 'lahma-basal-saidi', tomato: 'tamatem-mahshi',
    chicken: 'sodoor-tasa', beef: 'lahma-basal-saidi', zucchini: 'siniyet-kousa-bil-ferakh',
    pasta: 'cacio-e-pepe', rice: 'roz-bil-kebda', potato: 'batates-zaatar',
    fish: 'samak-mousa-maqli', shrimp: 'gambari-banieh', tuna: 'pasta-tuna-saria',
    spinach: 'spanakh-lahma', garlic: 'thoumia', radish: 'fattoush', leek: 'mutabbaq',
    paste: 'masgouf', coriander: 'batata-harra', dill: 'timman-bagilla',
    stock: 'shorba-kousa-bil-crema', flour: 'baladi-bread', mushroom: 'risotto',
    lemon: 'asiir-laymoun-na3na3',
    pepper: 'mahshi-felfel', cauliflower: 'arnabit-maqli', eggs: 'beid-basturma',
    cheese: 'sambousek-cheese', eggplant: 'raheb-salad', bread: 'fattet-batenjan', yogurt: 'zabadi-baladi'
  };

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
    'بيضه': 'eggs', 'فراخه': 'chicken', 'ملوخيا': 'molokhia', 'كسكسي': 'couscous', 'كسكسى': 'couscous',
    'كزبره': 'coriander', 'كزبرة': 'coriander', 'طماطماية': 'tomato', 'طماطمايه': 'tomato',
    'لفت': 'turnip', 'لفته': 'turnip',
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
  var mainCount = {}, titleOf = {}, dishByTitle = {}, titleWords = {};
  (window.RECIPES || []).forEach(function (r) {
    var ws = norm(r.t).split(' '), seen = {};
    for (var wi = 0; wi < ws.length; wi++) {
      var w = ws[wi];
      if (w.length < 3) continue;
      /* الكلمة بالـ«ال» ومن غيرها: «قريش» لازم تلاقي «الجبنة القريش» */
      var forms = [w, w.replace(/^ال/, '')];
      for (var fi = 0; fi < forms.length; fi++) {
        var fw = forms[fi];
        if (fw.length < 3 || seen[fw]) continue;
        seen[fw] = 1;
        (titleWords[fw] = titleWords[fw] || []).push(r.id);
      }
    }
  });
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

  /* مسافة تعديل للاقتراح بس: بتعرض احتمالات والزائر بيدوس. مفيش تبديل تلقائي. */
  function dist(a, b) {
    var m = a.length, n = b.length, prev = [], cur = [], i, j;
    if (Math.abs(m - n) > 3) return 99;
    for (j = 0; j <= n; j++) prev[j] = j;
    for (i = 1; i <= m; i++) {
      cur[0] = i;
      for (j = 1; j <= n; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1));
      }
      prev = cur.slice();
    }
    return prev[n];
  }

  /* كلمة من عنوان طبق: التخمين بالمكوّنات مش مفيد هنا، والاسم الكامل هو المسار المدعوم */
  function dishWordCount(w) {
    var k = norm(w).replace(/^(و|ال)/, '');
    var hits = titleWords[k] || null;
    return hits ? hits.length : 0;
  }

  function suggestionsFor(w) {
    var out = [], i, k, d, t;
    var base = norm(w).replace(/^و/, '');
    if (base.length < 4) return out;
    for (i = 0; i < keys.length && out.length < 3; i++) {
      k = keys[i];
      if (k.length < 4 || Math.abs(k.length - base.length) > 2) continue;
      d = dist(base, norm(k));
      if (d <= 2 && tagOfKey[k]) out.push({ kind: 'tag', tag: tagOfKey[k], text: k });
    }
    for (i = 0; i < R.length && out.length < 3; i++) {
      t = norm(R[i].t);
      if (Math.abs(t.length - base.length) > 3) continue;
      if (dist(base, t) <= 2) out.push({ kind: 'dish', id: R[i].id, text: R[i].t });
    }
    return out;
  }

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
  /* كلمات وظيفية: مش مكوّنات ولا أطباق، ومش المفروض تظهر في «مش عارفين» أبدًا */
  var STOPWORDS = { 'على': 1, 'علي': 1, 'في': 1, 'من': 1, 'مع': 1, 'عن': 1, 'الى': 1, 'إلى': 1, 'و': 1, 'او': 1, 'أو': 1,
    'ثم': 1, 'ب': 1, 'ل': 1, 'كمان': 1, 'كده': 1, 'كدا': 1, 'شوية': 1, 'شويه': 1, 'يا': 1, 'اللي': 1, 'اللى': 1, 'هو': 1, 'هي': 1,
    'حاجة': 1, 'حاجه': 1, 'ده': 1, 'دي': 1, 'دا': 1, 'لو': 1, 'ولا': 1, 'برضو': 1, 'بردو': 1, 'بس': 1 };
  /* تعبيرات وقت: بتتحسب وقت قصير ومش مكوّن ومش «مش عارفين» */
  var TIMEWORDS = { 'سريع': 1, 'السريع': 1, 'سريعة': 1, 'السريعة': 1, 'سريعه': 1, 'السريعه': 1, 'بسرعة': 1, 'بسرعه': 1,
    'مستعجل': 1, 'مستعجلة': 1, 'مستعجله': 1, 'مستعجلين': 1 };

  function dishLookup(text) {
    var t = norm(text).replace(/^(عندي|عندى|معايا|عايز|عايزه|عايزة|عاوز|عاوزه|انا|أنا)\s+/, '')
      .replace(/[.،!?؟]+$/, '').trim();
    return dishByTitle[t] || null;
  }

  function parse(text) {
    var raw = String(text || '').split(/[\s،,+؛;\/\.\:\-]+/);
    var out = { tags: [], without: [], unknown: [], dish: null, words: [] }, neg = false, i, w, tag;
    /* اللي كتبته اسم طبق عندنا؟ نروح للطبق نفسه، مش «مش عارفين» */
    out.dish = dishLookup(text);
    var words = [];
    for (i = 0; i < raw.length; i++) { w = norm(raw[i]); if (w) words.push(w); }
    for (i = 0; i < words.length; i++) {
      w = words[i];
      if (w.length >= 3) out.words.push(w);
      if (/^[0-9٠-٩]+$/.test(w) || SKIP[w]) continue;
      if (SENTENCE_WORDS[w] || SENTENCE_WORDS[w.replace(/^و/, '')]) continue;   /* كلام عن المزاج أو الوقت، مش مكوّن */
      if (TIMEWORDS[w] || TIMEWORDS[w.replace(/^ال/, '')] || STOPWORDS[w] || STOPWORDS[w.replace(/^و/, '')]) continue;
      if (GENERIC[w] || GENERIC[w.replace(/^و/, '')]) continue;   /* لفظ عام: مش مكوّن */
      if (NEG[w]) { neg = true; continue; }
      tag = null;
      if (i + 1 < words.length && !SKIP[words[i + 1]]) tag = matchWord(w + ' ' + words[i + 1]);
      if (!tag) tag = matchWord(w);
      if (!tag && (dishByTitle[w] || dishByTitle[w.replace(/^و/, '')])) {
        out.dish = dishByTitle[w] || dishByTitle[w.replace(/^و/, '')];
        tag = matchWord(w);            /* الكلمة دي مكوّن كمان: بنحتفظ بيه لو المطبخ المختار مش مطابق */
        if (!tag) continue;
      }
      /* كلمة من اسم طبق موجود: الاسم أقوى إشارة عندنا */
      if (!tag) {
        var bare = w.replace(/^(و|ال)/, '');
        var hits = titleWords[w] || titleWords[bare] || null;
        if (hits && hits.length === 1) { out.dish = hits[0]; tag = matchWord(w); if (!tag) continue; }
      }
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
    /* اتعرّف على اسم طبق: كلمات اسمه جزء منه، مش «مش عارفين» */
    if (out.dish && out.unknown.length) {
      var _t = norm(out.dish.t);
      out.unknown = out.unknown.filter(function (w) {
        var k = norm(w).replace(/^(و|ال)/, '');
        return _t.indexOf(k) < 0 && _t.indexOf(norm(w)) < 0;
      });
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
    { id: 'egy', label: 'مصري' },
    { id: 'saudi', label: 'سعودي' },
    { id: 'emirati', label: 'إماراتي' },
    { id: 'iraqi', label: 'عراقي' },
    { id: 'shami', label: 'شامي' },
    { id: 'any', label: 'أي حاجة' }
  ];
  function cuisineOf(id) { return byId(CUISINES, id); }
  /* بلد الطبق بيتقرا من بياناته نفسها: اسم التصنيف الأول، وبعده التاجات، وبعده كلمة بلد في اسم الطبق.
     «أكلات تراثية» و«سناكس» و«فرنسي/إيطالي» مش بلد، فمابتحددش فلتر لوحدها — والتراثي بيتحسب مصري
     إلا لو فيه إشارة بلد تانية في اسمه أو تاجاته (مسخن فلسطيني ← شامي، مقلوبة تاجها شام ← شامي). */
  var CUISINE_WORD = {
    'مصري': 'egy', 'حلو مصري': 'egy',
    'سعودي': 'saudi', 'حلو سعودي': 'saudi',
    'عراقي': 'iraqi',
    'لبناني': 'shami', 'شامي': 'shami', 'شام': 'shami', 'سوري': 'shami', 'فلسطيني': 'shami', 'أردني': 'shami',
    'خليجي': 'gulf', 'يمني': 'gulf', 'عماني': 'gulf', 'إماراتي': 'emirati', 'قطري': 'gulf', 'كويتي': 'gulf', 'بحريني': 'gulf',
    'مغربي': 'other', 'تونسي': 'other', 'تركي': 'other', 'فرنسي': 'other', 'إيطالي': 'other', 'هندي': 'other',
    'صيني': 'other', 'ياباني': 'other', 'كوري': 'other', 'مكسيكي': 'other', 'يوناني': 'other', 'أمريكي': 'other',
    'إسباني': 'other', 'روسي': 'other', 'ألماني': 'other', 'إنجليزي': 'other', 'تايلاندي': 'other', 'فيتنامي': 'other'
  };
  var CUIS_CACHE = {};
  function dishCuisines(r) {
    if (CUIS_CACHE[r.id]) return CUIS_CACHE[r.id];
    var out = {}, i, w, toks;
    if (CUISINE_WORD[r.cname]) out[CUISINE_WORD[r.cname]] = 1;
    for (i = 0; i < r.tags.length; i++) if (CUISINE_WORD[r.tags[i]]) out[CUISINE_WORD[r.tags[i]]] = 1;
    toks = titleOf[r.id].split(/[^\u0621-\u064A]+/);
    for (i = 0; i < toks.length; i++) { w = CUISINE_WORD[toks[i].replace(/^ال/, '')]; if (w) out[w] = 1; }
    if (!Object.keys(out).length && r.cname === 'أكلات تراثية') out.egy = 1;
    CUIS_CACHE[r.id] = out;
    return out;
  }
  function inCuisine(r, id) {
    if (!id || id === 'any') return true;
    return !!dishCuisines(r)[id];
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
  /* اتحدد بضغطة على اقتراح؟ عشان الكارت يقول «اخترتيها» مش «كتبتي اسمها» */
  var pickedByTap = false;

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
    var first = (st.tags.length && have.indexOf(st.tags[0]) > -1) ? 1 : 0;   /* بيغطي أول مكوّن كتبته */
    /* الخريطة بتحكم المكوّن الواحد بس؛ مع أكتر من مكوّن، التغطية هي اللي بتحكم */
    var pin = (st.tags.length === 1 && PICK[st.tags[0]] === r.id) ? 1 : 0;
    var egy = (r.cname === 'مصري' || EGY[r.cname]) ? 1 : 0;
    /* طبق حلو مش بياخد مكان طبق مالح لما اللي مكتوب مكوّن مالح */
    var sv = 0, sw = 0, sq;
    for (sq = 0; sq < st.tags.length; sq++) {
      if (SAVOURY[st.tags[sq]]) sv = 1;
      if (SWEETISH[st.tags[sq]]) sw = 1;
    }
    var sweetBlock = (sv && !sw && isSweetDish(r)) ? 1 : 0;
    /* اسم الطبق فيه المكوّن؟ «ملوخية خضراء بالتقلية» قبل «شلولو»، و«فول بالزيت الحار» قبل «طعمية» */
    var named = 0, namedStart = 0, nw = (st.words && st.words.length) ? st.words : null, nk;
    var ttl = titleOf[r.id], ttlBare = ttl.replace(/^ال/, '');
    if (nw) {
      for (nk = 0; nk < nw.length; nk++) {
        if (ttl.indexOf(nw[nk]) > -1) named = 1;
        if (ttl.indexOf(nw[nk]) === 0 || ttlBare.indexOf(nw[nk]) === 0) { namedStart = 1; named = 1; }
        if (namedStart) break;
      }
    } else {
      for (i = 0; i < have.length; i++) {
        if (titleOf[r.id].indexOf(norm(label(have[i]))) > -1) { named = 1; break; }
      }
    }
    /* القاعدة العامة: لو فيه صفحة اسمها هو المكوّن نفسه («الزبادي البلدي»، «الجبنة القريش»،
       «القشطة البلدية»)، الصفحة دي بتغلب أي طبق تاني — مهما كان التاني مغطّي أكتر.
       بتتطبق على المكوّن الواحد بس: مع أكتر من مكوّن، التغطية هي اللي بتحكم. */
    var selfNamed = (namedStart && st.tags.length === 1 && mainSet[st.tags[0]]) ? 1 : 0;
    return { r: r, s: s, first: first, named: named, namedStart: namedStart, selfNamed: selfNamed, pin: pin, egy: egy, sweetBlock: sweetBlock, ord: ordinariness(r, need), cent: cent, sweet: isSweetDish(r), have: have, haveMain: haveMain, main: main, need: need,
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
      return a.sweetBlock - b.sweetBlock                       /* حلو مايغلبش مكوّن مالح */
        || b.pin - a.pin                                     /* الطبق المصري المقصود للمكوّن ده */
        || b.selfNamed - a.selfNamed                         /* صفحة اسمها هو المكوّن نفسه بتغلب أي طبق */
        || b.have.length - a.have.length                       /* يستخدم أكتر من اللي كتبته */
        || b.namedStart - a.namedStart                         /* واسمه بيبدأ بالمكوّن، فهو هو */
        || b.named - a.named                                   /* واسمه على المكوّن، مش بس مستخدمه */
        || b.haveMain - a.haveMain                             /* والمكوّن أساسي في الطبق مش حشو */
        || a.missingMain.length - b.missingMain.length
        || b.egy - a.egy                                       /* وبعد كده المصري قبل أي مطبخ تاني */
        || b.first - a.first                                   /* تعادل: اللي بيغطي أول مكوّن كتبته يتقدّم */
        || (st.mood === 'sweet' ? 0 : a.sweet - b.sweet)      /* حلو مش بيجاوب على مكوّن مش حلو */
        || a.cent - b.cent                                     /* مكوّنها هو أساس الطبق، مش حاجة جانبية */
        || a.missing.length - b.missing.length
        || b.ord - a.ord
        || b.s - a.s
        || a.r.time - b.r.time;
    });
    return out;
  }

  /* الشوربة مش إجابة على «عندي بصلة»، لكن لو هي طلبت شوربة أو مرقة تبقى هي الإجابة */
  function isSoupDish(r) {
    if (!r) return false;
    for (var j = 0; j < (r.tags || []).length; j++) if (r.tags[j] === 'شوربة') return true;
    return norm(r.t).indexOf('شوربه') === 0;
  }

  function isSide(r) {
    if (SIDE_IDS[r.id]) return true;
    for (var j = 0; j < r.tags.length; j++) if (SIDE_TAGS[r.tags[j]]) return true;
    return false;
  }
  function viable(x, st, gap, allowSide, relaxHead, relaxCuisine) {
    var T = byId(TIMES, st.time);
    gap = gap || 1;
    /* المطابقة على مكوّنات الوصفة نفسها (ingTags) مش على الاسم: الطبق اللي مكوّناته فيها
       اللي كتبته ده مطابق حقيقي، مش تخمين. والمكوّن بيتعرض زي ما هو، مفيش تبديل. */
    if (st.tags.length) {
      var uses = false, q;
      for (q = 0; q < st.tags.length; q++) if (x.r.ingTags.indexOf(st.tags[q]) > -1) { uses = true; break; }
      if (!uses) return false;
      if (x.have.length === 0) {
        /* الاسم لوحده مش مطابقة مكوّن: لازم المكوّن يكون مسجّل في الوصفة نفسها.
           الاستثناء الوحيد: مكوّن أساسي في المطبخ (ملح، سكر، زيت…) اللي بنشيله من الحساب عمدًا. */
        var stapleOnly = true, sq2;
        for (sq2 = 0; sq2 < st.tags.length; sq2++) {
          if (x.r.ingTags.indexOf(st.tags[sq2]) > -1 && !STAPLES[st.tags[sq2]]) stapleOnly = false;
        }
        if (!stapleOnly) return false;
      }
      if (st.tags.length >= 2 && x.have.length < 2) return false; /* وعندها اتنين، يستخدم اتنين */
      if (x.missingMain.length > gap) return false;
    }
    if (!allowSide && st.mood !== 'light' && (isSide(x.r) || x.r.cname === SNACK)) return false;
    if (!allowSide && !st.wantsSoup && isSoupDish(x.r)) return false;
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
      if (!inCuisine(R[i], st.cuisine)) continue;   /* الوعد بيحترم المطبخ اللي اختارته */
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
    } else parts.push('مش قايسين اللي عندك على الطبق ده — دي مكوّناته');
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

  function missHtml(x, scored) {
    if (!x.missing.length && !x.bad.length) return '<p class="enk-ok">✓ كل المكوّنات عندك</p>';
    var h = '';
    if (x.missing.length) {
      var first = x.missing[0], sub = subFor(first);
      /* لو مفيش مكوّنات اتكتبت، مفيش «ناقصك» — دي مكوّنات الطبق نفسه */
      h += '<p class="enk-miss"><span>' + (scored === false ? 'مكوّناته:' : 'ناقصك:') + '</span> ' + x.missing.slice(0, 3).map(function (t) { return esc(label(t)); }).join('، ') + (x.missing.length > 3 ? ' وغيرها' : '') + '</p>';
      if (sub) h += '<p class="enk-altsub"><span>بديل ' + esc(label(first)) + ':</span> ' + esc(firstSentence(sub, 96)) + ' <a href="../badayel/">كل البدائل</a></p>';
      else h += '<p class="enk-altsub">لو ' + esc(label(first)) + ' مش موجود، <a href="../badayel/">شوفي بدايله</a>.</p>';
    }
    if (x.bad.length) h += '<p class="enk-miss warn"><span>فيه اللي مش عايزه:</span> ' + x.bad.map(function (t) { return esc(label(t)); }).join('، ') + '</p>';
    return h;
  }

  /* عدد الأفراد بالعربي: 1 فرد واحد، 2 فردين، 3–10 أفراد، 11+ فرد */
  function servesTxt(n) {
    n = Number(n) || 0;
    if (n === 1) return 'فرد واحد';
    if (n === 2) return 'فردين';
    if (n >= 3 && n <= 10) return n + ' أفراد';
    return n + ' فرد';
  }
  function heroCard(x, st, best, note) {
    var r = x.r;
    return '<article class="enk-card' + (best ? ' best' : '') + '" data-id="' + esc(r.id) + '">' +
      (best ? '<span class="enk-badge">ده اللي تعمليه دلوقتي</span>' : '') +
      '<div class="enk-top">' + (st.tags.length ? ring(x.have.length, x.need.length) : '<span class="enk-emoji" aria-hidden="true"><b>' + r.time + '</b><i>دقيقة</i></span>') +
      '<div class="enk-head"><h3><a href="' + href(r) + '">' + esc(r.t) + '</a></h3>' +
      '<p class="enk-meta">' + esc(r.cname) + ' · ⏱ ' + r.time + ' دقيقة' + (r.crest ? ' ' + esc(r.crest) : '') + ' · ' + servesTxt(r.serves) + ' · ' + esc(r.diff) + '</p>' +
      (st.tags.length ? '<p class="enk-match">عندك ' + x.have.length + ' من ' + x.need.length + ' مكوّنات</p>' : '') + '</div></div>' +
      '<p class="enk-why">' + esc(whyLine(x, st)) + '</p>' +
      (note ? '<p class="enk-note">' + esc(note) + '</p>' : '') +
      (x.have.length ? '<p class="enk-have"><span>عندك:</span> ' + x.have.slice(0, 4).map(function (t) { return esc(label(t)); }).join('، ') + (x.have.length > 4 ? ' وغيرها' : '') + '</p>' : '') +
      missHtml(x, !!st.tags.length) +
      '<div class="enk-acts"><a class="btn btn-primary" href="' + href(r) + '">افتحي الوصفة</a>' +
      '<button class="btn btn-ghost" type="button" data-act="shuffle">مش عاجبني</button>' +
      '<button class="btn btn-ghost" type="button" data-act="share">شاركي</button></div>' +
      '</article>';
  }

  function altCard(x, st) {
    var r = x.r;
    return '<a class="enk-alt" href="' + href(r) + '"><b>' + esc(r.t) + '</b>' +
      '<span>' + r.time + ' دقيقة' + (r.crest ? ' ' + esc(r.crest) : '') + ' · ' + esc(r.cname) + '</span>' +
      '<i>' + (x.missing.length === 0 ? 'كله عندك'
        : 'ناقصك ' + x.missing.length + ': ' + x.missing.slice(0, 2).map(function (t) { return esc(label(t)); }).join('، ') +
          (x.missing.length > 2 ? ' وغيرها' : '')) + '</i></a>';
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
          ? (st.unknown.some(function (w) { return dishWordCount(w); })
             ? 'اللي كتبتيه اسم طبق عندنا، بس مش الاسم الكامل. اكتبي اسم الطبق كامل زي «مجبوس دجاج» أو «هريس سعودي»، أو اكتبي المكوّنات اللي عندك.'
             : 'الكلمات دي مش في القاموس اللي عندنا، فمش عارفين ندوّر بيها. جرّبي كلمة أبسط زي مكرونة، بيض، أو فراخ.')
          : 'اكتبي المكوّنات اللي عندك في البيت، زي مكرونة وبيض وطماطم.') + '</p>' +
        '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
    }
    /* مفيش طبق مؤهل: بنقولها مرة واحدة، من غير عنوان بيوعد بقايمة أو بكارت مش موجود.
       اقتراح واحد ملموس بس (زوّدي كذا يفتحلك كذا) لأنه رقم محسوب، مش وعد. */
    var head = 'مفيش ترشيح مناسب للاختيارات دي';
    if (st.cuisine && st.cuisine !== 'any') head = 'مفيش ' + cuisineOf(st.cuisine).label + ' ينفع بالحاجات دي';
    var why = 'الاختيارات اللي مع بعضها هي اللي ضيّقت الدايرة: ' +
      st.tags.map(function (t) { return '«' + label(t) + '»'; }).join(' + ') +
      '. مش معناه إن المكوّن مش موجود في الوصفات.';
    var tip = '', u = unlocks(st);
    /* الرقم هنا لازم يعد اللي هيترسم فعلًا: الصفحة مابتوريش أكتر من ٣ كروت، فمش بنقول «عندك ٧ أطباق» */
    if (u.ings.length) {
      var dn = Math.min(u.ings[0].n, 3);
      tip = 'أقرب تعديل: لو زوّدتي «' + label(u.ings[0].tag) + '» يبقى عندك ' +
        (dn === 1 ? 'طبق واحد' : dn === 2 ? 'طبقين' : 'تلات أطباق') + '.';
    }
    return '<div class="enk-empty"><h3>' + esc(head) + '</h3>' +
      '<p>' + esc(why) + '</p>' +
      (tip ? '<p class="enk-note">' + esc(tip) + '</p>' : '') +
      '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
  }

  function render() {
    if (!out) return;
    /* توابل ومنكهات لوحدها مش أكلة: «سكر» مش قرع العسل، و«ملح» مش ترمس مملح */
    if (state.tags.length && state.mood !== 'sweet') {
      var q, onlySeas = true, needsMain = true;
      for (q = 0; q < state.tags.length; q++) {
        if (!SEASONING[state.tags[q]]) onlySeas = false;
        if (!(SEASONING[state.tags[q]] || NEEDS_MAIN[state.tags[q]])) needsMain = false;
      }
      if (onlySeas || needsMain) {
        var words = state.tags.map(function (t) { return '«' + label(t) + '»'; }).join(' + ');
        out.innerHTML = '<div class="enk-empty"><h3>' + (onlySeas ? 'دي توابل مش مكوّن أساسي' : 'محتاجين المكوّن الأساسي') + '</h3>' +
          '<p>' + esc(words) + (onlySeas
            ? ' بتتعرّف، بس التوابل لوحدها مش بتحدد الأكلة. اكتبي المكوّن الأساسي اللي عندك: فراخ، مكرونة، بطاطس، أو سمك.'
            : ' مش كفاية لوحدها. اكتبي «لحمة مفرومة» أو «فراخ مفرومة» ونقولك تعملي إيه.') + '</p>' +
          '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
        out.classList.remove('swapping');
        if (countEl) countEl.textContent = '';
        if (tipEl) tipEl.textContent = '';
        return;
      }
    }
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
    /* الخريطة بتتطبق على المكوّن الواحد بس: لو كتبت أكتر من مكوّن، التغطية هي اللي بتحكم */
    var pinned = false;
    if (state.tags.length === 1 && PICK[state.tags[0]]) {
      var pinId = PICK[state.tags[0]], pg;
      for (i = 0; i < ranked.length; i++) {
        if (ranked[i].r.id !== pinId) continue;
        for (pg = 1; pg <= maxGap; pg++) {
          /* الخريطة بتحسم حتى لو الطبق جانبي بطبيعته (فتوش، لفت مخلل) */
          if (viable(ranked[i], state, pg) || viable(ranked[i], state, pg, true)) {
            ok = [ranked[i]]; gap = pg; pinned = true; break;
          }
        }
        break;
      }
    }
    /* مكوّن واحد: لو فيه طبق اسمه على المكوّن أو المكوّن أساسي فيه، هو الأول — حتى لو محتاج
       مكوّن زيادة، لأن ده الطبق اللي حد يقصده مش طبق بيستخدمه كحشو. */
    if (state.tags.length === 1 && !ok.length) {
      var bestNamed = null, bnGap = 0, pg2, pass;
      /* الأول: طبق اسمه على المكوّن. بعده: طبق المكوّن أساسي فيه. */
      for (pass = 0; pass < 4 && !bestNamed; pass++) {
        for (i = 0; i < ranked.length; i++) {
          if (ranked[i].sweetBlock) continue;   /* حلو ماياخدش أولوية على مكوّن مالح */
          if (pass === 0 ? !ranked[i].selfNamed : pass === 1 ? !ranked[i].namedStart : pass === 2 ? !ranked[i].named : !ranked[i].haveMain) continue;
          /* الأطباق الجانبية مش بتاخد الأولوية هنا: الخريطة هي اللي بتحسمها */
          for (pg2 = 1; pg2 <= maxGap; pg2++) {
            if (viable(ranked[i], state, pg2)) { bestNamed = ranked[i]; bnGap = pg2; break; }
          }
          if (bestNamed) break;
        }
      }
      if (bestNamed) { ok = [bestNamed]; gap = bnGap; pinned = true; }
    }
    /* المطبخ اللي اختارته مش بنغيّره من ورا ضهرها: لو مفيش فيه حاجة، بنقولها في اللوحة */
    var cPasses = 1;
    find:
    for (var cp = 0; cp < cPasses && !ok.length; cp++) {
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
    /* مفيش حاجة في الوقت المطلوب: بنعرض أقرب حاجة بالوقت ونقول وقتها الحقيقي،
       من غير ما نخرج بره المطبخ المختار — ولو مفيش حاجة قريبة أصلًا تفضل «مفيش ترشيح». */
    var timeNote = '';
    if (!ok.length && state.time !== 'tany' && state.tags.length) {
      var wideT = { tags: state.tags, without: state.without, time: 'tany', mood: state.mood, budget: state.budget, cuisine: state.cuisine, skip: state.skip };
      for (var tg = 1; tg <= maxGap && !ok.length; tg++) {
        for (i = 0; i < ranked.length && ok.length < 6; i++) if (viable(ranked[i], wideT, tg)) ok.push(ranked[i]);
        if (ok.length) gap = tg;
      }
      if (ok.length) timeNote = 'أقرب حاجة عندنا ' + ok[0].r.time + ' دقيقة، مش على السريع.';
    }
    if (String(state.text || '').trim() && !state.tags.length) ok = [];
    var dishHit = null, rejectedDish = null;
    if (state.dish) {
      for (i = 0; i < ranked.length; i++) if (ranked[i].r.id === state.dish) { dishHit = ranked[i]; break; }
      if (dishHit && state.tags.length) {
        /* اسم الطبق مش بيغلب المكوّنات: لازم الطبق ده يستخدم حاجة من اللي كتبته.
           «فراخ بطاطس على السريع» مكانش المفروض تروح لكوكيز لأن في طبق اسمه فيه «سريع». */
        var usesTyped = false, ui;
        for (ui = 0; ui < state.tags.length; ui++) if (dishHit.r.ingTags.indexOf(state.tags[ui]) > -1) { usesTyped = true; break; }
        if (!usesTyped) dishHit = null;
      }
      /* المطبخ المختار بيحكم على كل حاجة معروضة، حتى لو الكلمة طلعت اسم طبق */
      if (dishHit && !inCuisine(dishHit.r, state.cuisine)) { rejectedDish = dishHit; dishHit = null; }
    }
    /* مكوّن مش أساسي في الطبق ومش في اسمه: ميحسمش لوحده، بنعرض اختيارات بتأكيد بضغطة */
    var choose = null;
    if (state.tags.length === 1 && ok.length && !pinned && !ok[0].named && !ok[0].haveMain) choose = ok.slice(0, 3);
    var html;
    if (dishHit) {
      html = heroCard(dishHit, state, true, pickedByTap ? 'اخترتي «' + dishHit.r.t + '» بنفسك، فدي هي.' : 'كتبتي اسم طبق عندنا، فده هو.');
      pickedByTap = false;
      if (countEl) countEl.textContent = '';
      if (tipEl) tipEl.textContent = '';
    } else if (rejectedDish) {
      html = '<div class="enk-empty"><h3>مفيش ' + esc(cuisineOf(state.cuisine).label) + ' فيه «' + esc(String(state.text || '').trim()) + '»</h3>' +
        '<p>«' + esc(rejectedDish.r.t) + '» مش من ' + esc(cuisineOf(state.cuisine).label) + '، فمش بنعرضه وانت مختار المطبخ ده. حوّلي على «أي حاجة» لو عايزة تشوفيه، أو اكتبي مكوّن تاني.</p>' +
        '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
      if (countEl) countEl.textContent = '';
      if (tipEl) tipEl.textContent = '';
    } else if (choose) {
      html = '<div class="enk-empty"><h3>«' + esc(label(state.tags[0])) + '» لوحده مش بيحدد طبق</h3>' +
        '<p>المكوّن ده موجود في أكتر من طبق بس مش أساسي فيهم. اختاري واحد:</p>' +
        '<u class="enk-sugrow">' + choose.map(function (x) {
          return '<button type="button" class="enk-chip sug" data-pickdish="' + esc(x.r.t) + '">' + esc(x.r.t) +
            ' <i>(' + (x.missing.length ? 'ناقصك ' + x.missing.length : 'كله عندك') + ')</i></button>';
        }).join('') + '</u>' +
        '<p class="enk-hintline">ولو لسه، <a href="../nafsi/">جرّبي «نفسي في إيه؟»</a> أو <a href="../search/">دوّري بالاسم</a>.</p></div>';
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
      /* العدّاد بيعد الكروت اللي بتترسم تحتيه بالظبط — مش كل اللي الترتيب شايفه.
         ولو الكروت مش متساوية في النقص، بنقول العدد بس: ممنوع السطر يدّعي حاجة مش صحيحة عن كل الكروت. */
      var shownCards = [hero].concat(alts), n = shownCards.length, ready = 0, minMiss = 99, maxMiss = -1, miss;
      for (i = 0; i < shownCards.length; i++) {
        miss = shownCards[i].missing.length;
        if (!miss) ready++;
        if (miss < minMiss) minMiss = miss;
        if (miss > maxMiss) maxMiss = miss;
      }
      function missingWords(m) { return m === 1 ? 'مكوّن واحد' : m === 2 ? 'حاجتين' : m === 3 ? 'تلاتة' : m + ' مكوّنات'; }
      function cardsWord(k) { return k === 1 ? 'طبق واحد' : k === 2 ? 'طبقين' : k === 3 ? 'تلات أطباق' : k + ' أطباق'; }
      var countTxt = '';
      if (alts.length) {
        if (ready === n) {
          countTxt = n === 1 ? 'طبق واحد جاهز' : cardsWord(n) + ' جاهزين';
        } else if (minMiss === maxMiss) {
          var what = missingWords(minMiss), near = n - ready;
          countTxt = (ready ? (ready === 1 ? 'طبق واحد جاهز' : cardsWord(ready) + ' جاهزة') + '، و' : '') +
            (near === 1 ? 'طبق واحد ناقصه ' + what : near === 2 ? 'طبقين ناقصهم ' + what : cardsWord(near) + ' ناقصة ' + what) +
            (ready ? '' : ' بس');
        } else {
          countTxt = cardsWord(n);   /* الأعداد مختلفة: عدد الكروت بس، من غير أي وعد عن النقص */
        }
      }
      if (countEl) countEl.textContent = (!String(state.text || '').trim() || !alts.length) ? '' : countTxt;
      /* لو السطر بيقول إن الوقت أطول، مش بنكرر نفس الرقم في سطر «بس واخد…» جوه الكارت */
      var heroSt = timeNote ? mix(state, { time: 'tany' }) : state;
      html = heroCard(hero, heroSt, true, [headNote, cuisineNote, timeNote].filter(Boolean).join(' ')) +
        (alts.length ? '<h3 class="enk-alts-h">ولو مش عاجبك</h3><div class="enk-alts">' + alts.map(function (x) { return altCard(x, state); }).join('') + '</div>' : '');
    }
    out.innerHTML = html;
    out.classList.remove('swapping');
    if (tipEl) {
      tipEl.textContent = '';

      if (ok.length && !timeNote && state.time !== 'tany' && ok[0].missing.length > ok[0].have.length) {
        var wide = { tags: state.tags, without: state.without, time: 'tany', mood: state.mood, budget: state.budget, cuisine: state.cuisine, skip: state.skip };
        var okWide = [], wg;
        for (wg = 1; wg <= maxGap && !okWide.length; wg++) {
          for (i = 0; i < ranked.length && okWide.length < 6; i++) if (viable(ranked[i], wide, wg)) okWide.push(ranked[i]);
        }
        /* من غير رقم: الرقم كان بيعد أطباق مش معروضة ومش قابلة للوصول بضغطة */
        if (okWide.length && okWide[0].have.length > ok[0].have.length) {
          tipEl.textContent = 'مع الوقت ده أقرب حاجة ناقصها كتير. لو مدّيتي الوقت، هتلاقي حاجة أقرب للي عندك.';
        }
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
      /* اتعرّف على اسم الطبق: كلمات اسمه مش «مش عارفين» */
      if (state.dish) {
        var _dt = norm(state.dish.t);
        state.unknown = state.unknown.filter(function (w) { return _dt.indexOf(norm(w).replace(/^(و|ال)/, '')) < 0; });
      }
      if (state.unknown.length) {
        var sugHtml = '';
        state.unknown.forEach(function (w) {
          var raw = w.replace(/^و/, '');
          if (dishWordCount(raw)) return;   /* اسم طبق: منعرضش تخمين مكوّنات مالوش علاقة */
          var sug = suggestionsFor(raw);
          if (!sug.length) return;
          sugHtml += '<u class="enk-sugrow" data-word="' + esc(raw) + '"><i>يمكن تقصدي:</i>' +
            sug.map(function (x) {
              return '<button type="button" class="enk-chip sug" data-sug="' + esc(x.kind + ':' + (x.tag || x.id)) +
                '" data-word="' + esc(raw) + '">' + esc(x.text) + '</button>';
            }).join('') + '</u>';
        });
        unkBox.innerHTML = '<b>مش عارفين:</b> ' + state.unknown.map(function (w) { return '<span>' + esc(w.replace(/^و/, '')) + '</span>'; }).join(' ') +
          (sugHtml || '<em>مش عارفينها كمكوّن. لو هي اسم طبق، اكتبي اسمه كامل زي «مجبوس دجاج»، أو اكتبي المكوّنات اللي عندك.</em>');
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
    state.tags = p.tags; state.without = p.without; state.unknown = p.unknown; state.dish = p.dish; state.words = p.words || [];
    state.wantsSoup = /شورب|شوربه|مرق/.test(String(text || ''));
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
      var pd = e.target.closest('[data-pickdish]');
      if (pd) {
        /* التأكيد بضغطة: الطبق اللي اتداس عليه بس */
        input.value = pd.getAttribute('data-pickdish');
        pickedByTap = true;
        commit(input.value);
        return;
      }
      var sg = e.target.closest('[data-sug]');
      if (sg) {
        /* التأكيد بضغطة: الرد بيتبني على اللي اتداس عليه بس */
        var val = sg.getAttribute('data-sug'), raw = sg.getAttribute('data-word') || '';
        var now = input.value, next2;
        if (val.indexOf('tag:') === 0) {
          next2 = now.replace('و' + raw, label(val.slice(4))).replace(raw, label(val.slice(4)));
        } else {
          next2 = sg.textContent;
        }
        input.value = next2.replace(/\s+/g, ' ').trim();
        commit(input.value);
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
          var url = location.href, title = 'مطبخ الإنقاذ — حلة وملح';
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
