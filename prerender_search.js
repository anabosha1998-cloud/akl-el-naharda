// Regenerates the static recipe cards in search/index.html from assets/data.js.
// The search page must carry its full result list in the HTML itself, so the first paint
// already has the content and nothing shifts while the page loads. Run by /tmp/publish.py
// before the gate; `python3 preflight.py` fails if the page and data.js disagree.
const fs = require('fs');
const path = require('path');
const ROOT = __dirname;
global.window = {};
eval(fs.readFileSync(path.join(ROOT, 'assets/data.js'), 'utf8'));
const R = global.window.RECIPES;
const dishMark = '<svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 18h28a14 14 0 0 1-28 0Zm8-5q-2-3 0-7m6 7q-2-3 0-8m6 8q-2-3 0-7m-14 25h16" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
let cards = '';
for (const r of R) {
  cards += '<div class="rcard-wrap">'
    + '<a class="rcard" href="../r/' + r.id + '/" style="--c:' + r.color + '">'
    + '<span class="rcard-emoji" aria-hidden="true">' + dishMark + '</span>'
    + '<span class="rcard-body"><b class="rcard-title">' + esc(r.t) + '</b>'
    + '<span class="rcard-meta"><span>⏱ ' + r.time + ' دقيقة</span></span>'
    + '<span class="rcard-cuis">' + esc(r.cname) + '</span></span></a>'
    + '<button class="fav-btn" type="button" data-fav="' + r.id + '" aria-label="أضيفي للمفضلة" aria-pressed="false">♡</button>'
    + '</div>';
}
const p = path.join(ROOT, 'search/index.html');
let h = fs.readFileSync(p, 'utf8');
const open = '<div class="rlist" id="searchResults">';
const i = h.indexOf(open);
if (i < 0) { console.error('prerender: #searchResults not found'); process.exit(1); }
const j = h.indexOf('</div>', i + open.length);
// the list contains nested divs, so find the matching close by counting
let depth = 1, k = i + open.length;
while (depth > 0 && k < h.length) {
  const nextOpen = h.indexOf('<div', k), nextClose = h.indexOf('</div>', k);
  if (nextClose < 0) break;
  if (nextOpen >= 0 && nextOpen < nextClose) { depth++; k = nextOpen + 4; }
  else { depth--; k = nextClose + 6; }
}
const close = k - 6;
h = h.slice(0, i + open.length) + cards + h.slice(close);
h = h.replace(/(<p class="search-count" id="searchCount" role="status">)[^<]*(<\/p>)/, '$1عدد الوصفات: ' + R.length + '$2');
fs.writeFileSync(p, h);
console.log('prerender: ' + R.length + ' cards in search/index.html');
