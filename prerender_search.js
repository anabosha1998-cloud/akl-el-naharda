// Regenerates search/index.html's static cards from assets/data.js, and the query filter that
// runs before the first paint.
//
// Two things keep this page at zero layout shift:
//   * the full result list is in the HTML, so the footer never waits for a script to fill it;
//   * when the URL carries ?q=, a small script in <head> computes the matches from data.js and
//     injects CSS that hides the non-matching cards, so the browser never paints the full list
//     and then prunes it. The same normaliser and haystack app.js filters with are used here,
//     so both agree.
// Run by tools/publish.py before the gate; preflight.py fails if the cards and data.js disagree.
const fs = require('fs');
const path = require('path');
const ROOT = __dirname;
const crypto = require('crypto');
const dataHash = crypto.createHash('md5').update(fs.readFileSync(path.join(ROOT, 'assets/data.js'))).digest('hex').slice(0, 8);
global.window = {};
eval(fs.readFileSync(path.join(ROOT, 'assets/data.js'), 'utf8'));
const R = global.window.RECIPES;
const dishMark = '<svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 18h28a14 14 0 0 1-28 0Zm8-5q-2-3 0-7m6 7q-2-3 0-8m6 8q-2-3 0-7m-14 25h16" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const minsTxt = t => {
  const m = /^(\d+)\s*دقيقة$/.exec(String(t).trim());
  if (!m) return t;
  const n = +m[1];
  if (n >= 3 && n <= 10) return n + ' دقائق';
  if (n === 2) return 'دقيقتين';
  return n + ' دقيقة';
};
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

let cards = '';
for (const r of R) {
  cards += '<div class="rcard-wrap" data-id="' + r.id + '">'
    + '<a class="rcard" href="../r/' + r.id + '/" style="--c:' + r.color + '">'
    + '<span class="rcard-emoji" aria-hidden="true">' + dishMark + '</span>'
    + '<span class="rcard-body"><b class="rcard-title">' + esc(r.t) + '</b>'
    + '<span class="rcard-meta"><span>⏱ ' + minsTxt(r.ctime || r.time + ' دقيقة') + '</span>' + (r.crest ? '<span>' + r.crest + '</span>' : '') + '</span>'
    + '<span class="rcard-cuis">' + esc(r.cname) + '</span></span></a>'
    + '<button class="fav-btn" type="button" data-fav="' + r.id + '" aria-label="أضيفي للمفضلة" aria-pressed="false">♡</button>'
    + '</div>';
}

const filter = '<script id="qfilter-boot">(function(){'
  + 'var q=(new URLSearchParams(location.search).get("q")||"");if(!q)return;'
  + 'var norm=function(s){return String(s||"").replace(/[\\u064B-\\u0652\\u0670\\u0640]/g,"")'
  + '.replace(/[\\u0623\\u0625\\u0622\\u0671]/g,"\\u0627").replace(/\\u0649/g,"\\u064A").replace(/\\u0629/g,"\\u0647")'
  + '.replace(/[\\u0624\\u0626]/g,"\\u0621").replace(/\\s+/g," ").trim().toLowerCase()};'
  + 'var k=norm(q),keep=[];'
  + '(window.RECIPES||[]).forEach(function(r){var hay=norm(r.t+" "+r.cname+" "+r.ings.map(function(x){return Array.isArray(x)?x.join(" "):x}).join(" ")+" "+(r.tags||[]).join(" "));'
  + 'if(hay.indexOf(k)>-1)keep.push(r.id)});'
  + 'var css="#searchResults .rcard-wrap{display:none!important}"'
  + '+keep.map(function(id){return "#searchResults .rcard-wrap[data-id=\\""+id+"\\"]{display:block!important}"}).join("");'
  + 'var s=document.createElement("style");s.id="qfilter";s.textContent=css;document.head.appendChild(s);'
  + 'window.__QKEPT=keep.length;})();<\/script>';

const countScript = '<script id="qcount">if(typeof window.__QKEPT==="number"){var c=document.getElementById("searchCount");'
  + 'if(c)c.textContent=window.__QKEPT?"عدد الوصفات: "+window.__QKEPT:"مفيش نتايج، جرّبي كلمة تانية";}<\/script>';

const p = path.join(ROOT, 'search/index.html');
let h = fs.readFileSync(p, 'utf8');

// strip whatever a previous run injected, so regenerating is idempotent: any inline block this
// generator ever wrote (filter, counter, in every past shape) is removed by its signature
h = h.replace(/<script\b[^>]*>[\s\S]*?<\/script>/g, function (m) {
  if (/\ssrc=/.test(m)) return m;
  if (/__QKEPT|qfilter|URLSearchParams\(location\.search\)/.test(m)) return '';
  return m;
});
// data.js must be parsed before the filter can read RECIPES, so it moves into <head>
h = h.replace(/<script src="\.\.\/assets\/data\.js[^"]*"><\/script>\n?/g, '');
const dataTag = '<script src="../assets/data.js?v=' + dataHash + '"></script>';
h = h.replace('</head>', dataTag + filter + '\n</head>');

// the cards themselves
const open = '<div class="rlist" id="searchResults">';
const i = h.indexOf(open);
if (i < 0) { console.error('prerender: #searchResults not found'); process.exit(1); }
let depth = 1, k = i + open.length;
while (depth > 0 && k < h.length) {
  const no = h.indexOf('<div', k), nc = h.indexOf('</div>', k);
  if (nc < 0) break;
  if (no >= 0 && no < nc) { depth++; k = no + 4; } else { depth--; k = nc + 6; }
}
h = h.slice(0, i + open.length) + cards + h.slice(k - 6);

// count line: static total, then corrected by the filter when a query is present
h = h.replace(/(<p class="search-count" id="searchCount" role="status">)[^<]*(<\/p>)/, '$1عدد الوصفات: ' + R.length + '$2' + countScript);
fs.writeFileSync(p, h);
console.log('prerender: ' + R.length + ' cards + query filter in search/index.html');
