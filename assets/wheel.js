/* عجلة الحظ — ناكل إيه النهاردة */
(function () {
  'use strict';
  var canvas = document.getElementById('wheelCanvas');
  if (!canvas) return;
  var ctx = canvas.getContext('2d');
  var spinBtn = document.getElementById('spinBtn');
  var resultBox = document.getElementById('wheelResult');
  var resultText = document.getElementById('wheelResultText');
  var listEl = document.getElementById('optList');
  var optInput = document.getElementById('optInput');
  var optCount = document.getElementById('optCount');
  var KEY = 'nakel_wheel';

  var COLORS = ['#D7442B', '#F2A63B', '#5B7A3A', '#B4573C', '#3E6FA8', '#9C4A6E', '#C9A227', '#4F8A6B', '#A9301C', '#7A6A3B', '#C2571F', '#2F6B5A'];
  var PRESETS = {
    food: ['مشويات', 'شاورما', 'فول وطعمية', 'أكل شرقي', 'كشري', 'بيتزا', 'فراخ مشوية', 'سمك'],
    fast: ['فول وطعمية', 'بيض بالطماطم', 'ساندويتشات جبنة', 'مكرونة بالصلصة', 'تونة وسلطة', 'عيش بالجبنة']
  };

  var options = load();
  var rotation = -Math.PI / 2;
  var spinning = false;
  var lastResult = '';

  function load() {
    try {
      var v = JSON.parse(localStorage.getItem(KEY));
      if (Array.isArray(v) && v.length >= 2) return v.slice(0, 12);
    } catch (e) {}
    return PRESETS.food.slice();
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(options)); } catch (e) {} }

  function draw() {
    var size = canvas.width, cx = size / 2, cy = size / 2, R = size / 2 - 6;
    ctx.clearRect(0, 0, size, size);
    var n = options.length, slice = (Math.PI * 2) / n;

    // خلفية
    ctx.beginPath(); ctx.arc(cx, cy, R + 4, 0, Math.PI * 2);
    ctx.fillStyle = '#FFF3E2'; ctx.fill();

    for (var i = 0; i < n; i++) {
      var start = rotation + i * slice, end = start + slice;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, R, start, end);
      ctx.closePath();
      ctx.fillStyle = COLORS[i % COLORS.length];
      ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,.75)';
      ctx.lineWidth = 3;
      ctx.stroke();

      // النص — يتقرا من بره لجوه، وبيصغر لو الكلمة طويلة
      ctx.save();
      ctx.translate(cx, cy);
      var mid = start + slice / 2;
      var flip = Math.cos(mid) < 0;
      ctx.rotate(flip ? mid + Math.PI : mid);
      ctx.textBaseline = 'middle';
      ctx.textAlign = flip ? 'left' : 'right';
      ctx.fillStyle = '#fff';
      ctx.shadowColor = 'rgba(0,0,0,.32)'; ctx.shadowBlur = 5;
      var label = options[i];
      var FAM = '"Noto Kufi Arabic","Noto Sans Arabic",Tahoma,sans-serif';
      var avail = R - 34 - 96;
      var fs = n > 10 ? 17 : n > 8 ? 19 : n > 6 ? 22 : 25;
      ctx.font = '700 ' + fs + 'px ' + FAM;
      var tw = ctx.measureText(label).width;
      if (tw > avail) {
        fs = Math.max(11, Math.floor(fs * avail / tw));
        ctx.font = '700 ' + fs + 'px ' + FAM;
      }
      ctx.fillText(label, (R - 34) * (flip ? -1 : 1), 0, avail);
      ctx.restore();
    }

    // الحلقة الخارجية
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2);
    ctx.lineWidth = 8; ctx.strokeStyle = '#fff'; ctx.stroke();

    // المؤشر
    ctx.save();
    ctx.translate(cx, 10);
    ctx.beginPath();
    ctx.moveTo(0, 26); ctx.lineTo(-17, -6); ctx.lineTo(17, -6); ctx.closePath();
    ctx.fillStyle = '#2B2118'; ctx.fill();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.stroke();
    ctx.restore();
  }

  function indexAtPointer() {
    var n = options.length, slice = (Math.PI * 2) / n;
    // المؤشر عند -90 درجة (فوق)
    var a = (-Math.PI / 2 - rotation) % (Math.PI * 2);
    if (a < 0) a += Math.PI * 2;
    return Math.floor(a / slice) % n;
  }

  function renderList() {
    listEl.innerHTML = '';
    optCount.textContent = options.length;
    options.forEach(function (name, i) {
      var li = document.createElement('li');
      var dot = document.createElement('span'); dot.className = 'opt-dot'; dot.style.background = COLORS[i % COLORS.length];
      var inp = document.createElement('input'); inp.className = 'opt-name'; inp.value = name; inp.maxLength = 24;
      inp.setAttribute('aria-label', 'اختيار ' + (i + 1));
      inp.addEventListener('change', function () {
        var v = inp.value.trim();
        if (!v) { inp.value = name; return; }
        options[i] = v; save(); draw();
      });
      var del = document.createElement('button'); del.className = 'opt-del'; del.type = 'button'; del.textContent = '✕';
      del.setAttribute('aria-label', 'امسحي ' + name);
      del.addEventListener('click', function () {
        if (options.length <= 2) { alert('لازم يكون فيه اختيارين على الأقل'); return; }
        options.splice(i, 1); save(); renderList(); draw();
      });
      li.appendChild(dot); li.appendChild(inp); li.appendChild(del);
      listEl.appendChild(li);
    });
    spinBtn.disabled = options.length < 2;
  }

  function addOption() {
    var v = optInput.value.trim();
    if (!v) return;
    if (options.length >= 12) { alert('١٢ اختيار كفاية!'); return; }
    options.push(v); optInput.value = ''; save(); renderList(); draw();
  }

  function spin() {
    if (spinning) return;
    spinning = true; spinBtn.disabled = true;
    resultBox.hidden = true;
    var n = options.length;
    var target = Math.floor(Math.random() * n);
    var slice = (Math.PI * 2) / n;
    // الزاوية المطلوبة لتقف الحصة target تحت المؤشر
    var want = -Math.PI / 2 - (target * slice + slice / 2);
    var turns = 5 + Math.floor(Math.random() * 3);
    var from = rotation;
    var to = want - Math.PI * 2 * turns;
    while (to > from - Math.PI * 2 * turns) to -= Math.PI * 2;
    var dur = 4200, t0 = null;

    function frame(ts) {
      if (!t0) t0 = ts;
      var p = Math.min(1, (ts - t0) / dur);
      var e = 1 - Math.pow(1 - p, 3);
      rotation = from + (to - from) * e;
      draw();
      if (p < 1) requestAnimationFrame(frame);
      else {
        spinning = false; spinBtn.disabled = false;
        var idx = indexAtPointer();
        lastResult = options[idx] || options[0];
        resultText.textContent = lastResult;
        resultBox.hidden = false;
        if (navigator.vibrate) navigator.vibrate(60);
        resultBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    }
    requestAnimationFrame(frame);
  }

  function shareText() {
    var t = 'القرعة قالت: ' + lastResult + ' 🎡';
    var u = location.href;
    return t + '\n' + u;
  }

  spinBtn.addEventListener('click', spin);
  document.getElementById('optAdd').addEventListener('click', addOption);
  optInput.addEventListener('keydown', function (e) { if (e.key === 'Enter') addOption(); });
  document.getElementById('spinAgain').addEventListener('click', spin);
  document.getElementById('shareResultWa').addEventListener('click', function () {
    window.open('https://wa.me/?text=' + encodeURIComponent(shareText()), '_blank');
  });
  document.getElementById('shareResultFb').addEventListener('click', function () {
    window.open('https://www.facebook.com/sharer/sharer.php?u=' + encodeURIComponent(location.href), '_blank');
  });
  document.querySelectorAll('[data-preset]').forEach(function (b) {
    b.addEventListener('click', function () {
      var k = b.getAttribute('data-preset');
      if (k === 'reset') { options = []; }
      else { options = PRESETS[k].slice(); }
      if (options.length < 2) options = ['اختيار ١', 'اختيار ٢'];
      save(); renderList(); draw();
    });
  });

  // ضبط دقة الرسم على الموبايل
  function fit() {
    var w = canvas.clientWidth || 320;
    var dpr = Math.min(window.devicePixelRatio || 1, 2.5);
    var target = Math.round(w * dpr);
    if (canvas.width !== target) { canvas.width = target; canvas.height = target; }
    draw();
  }
  window.addEventListener('resize', fit);
  renderList();
  fit();
})();
