/* قائمة الأقسام في الهيدر — بتتبني من كتالوج الوصفات نفسه، مش من قائمة مكتوبة بإيد */
(function(){
  'use strict';
  var btn = document.getElementById('menuBtn');
  var panel = document.getElementById('siteMenu');
  if(!btn || !panel) return;
  var base = panel.getAttribute('data-base') || './';
  var box = document.getElementById('menuSecs');

  function sections(){
    var out = [], seen = {};
    (window.RECIPES || []).forEach(function(r){
      if(!r || !r.slug || seen[r.slug]) return;
      seen[r.slug] = 1;
      out.push({slug:r.slug, name:r.cname, n:0});
    });
    out.forEach(function(s){
      s.n = (window.RECIPES || []).filter(function(r){ return r.slug === s.slug; }).length;
    });
    return out;
  }

  function build(){
    if(!box) return;
    var secs = sections();
    if(!secs.length){ secs = [
      {slug:'masry',name:'مصري'},{slug:'helw',name:'حلو مصري'},{slug:'turath',name:'أكلات تراثية'},
      {slug:'italy',name:'إيطالي'},{slug:'faransi',name:'فرنسي'},{slug:'lubnani',name:'لبناني'},
      {slug:'iraqi',name:'عراقي'},{slug:'saudi',name:'سعودي'},{slug:'saudi-helw',name:'حلو سعودي'},{slug:'emirati',name:'إماراتي'},{slug:'snacks',name:'سناكس'}]; }
    box.innerHTML = secs.map(function(s){
      return '<a href="' + base + s.slug + '/">' + s.name +
        '<span class="menu-n">' + (s.n ? s.n : '') + '</span></a>';
    }).join('');
  }

  function focusables(){
    return Array.prototype.slice.call(panel.querySelectorAll('a[href],button:not([disabled])'))
      .filter(function(el){ return el.offsetParent !== null; });
  }
  function setBackgroundInert(on){
    ['topbar','main','site-foot','tabbar'].forEach(function(){});
    Array.prototype.forEach.call(document.querySelectorAll('.topbar,main,.site-foot,.tabbar'), function(el){
      if(on){ el.setAttribute('inert',''); el.setAttribute('aria-hidden','true'); }
      else { el.removeAttribute('inert'); el.removeAttribute('aria-hidden'); }
    });
  }
  function open(){
    panel.hidden = false;
    panel.setAttribute('role','dialog');
    panel.setAttribute('aria-modal','true');
    panel.setAttribute('aria-label','أقسام الموقع');
    btn.setAttribute('aria-expanded','true');
    document.body.classList.add('menu-open');
    setBackgroundInert(true);
    var f = focusables();
    if(f.length) f[0].focus();
  }
  function close(){
    panel.hidden = true;
    panel.removeAttribute('role'); panel.removeAttribute('aria-modal');
    btn.setAttribute('aria-expanded','false');
    document.body.classList.remove('menu-open');
    setBackgroundInert(false);
  }
  panel.addEventListener('keydown', function(e){
    if(e.key !== 'Tab' || panel.hidden) return;
    var f = focusables();
    if(!f.length) return;
    var first = f[0], last = f[f.length-1];
    if(e.shiftKey && document.activeElement === first){ e.preventDefault(); last.focus(); }
    else if(!e.shiftKey && document.activeElement === last){ e.preventDefault(); first.focus(); }
  });

  btn.addEventListener('click', function(e){
    e.stopPropagation();
    if(panel.hidden){ open(); } else { close(); }
  });
  panel.addEventListener('click', function(e){
    var a = e.target.closest('a');
    if(a){ close(); return; }
    if(e.target === panel){ close(); }
  });
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && !panel.hidden){ close(); btn.focus(); } });
  build();
  if(window.RECIPES && window.RECIPES.length){ /* already built */ } else { window.addEventListener('load', build); }
})();
