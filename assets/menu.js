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
      {slug:'iraqi',name:'عراقي'},{slug:'saudi',name:'سعودي'},{slug:'snacks',name:'سناكس'}]; }
    box.innerHTML = secs.map(function(s){
      return '<a href="' + base + s.slug + '/index.html">' + s.name +
        '<span class="menu-n">' + (s.n ? s.n : '') + '</span></a>';
    }).join('');
  }

  function open(){ panel.hidden = false; btn.setAttribute('aria-expanded','true'); document.body.classList.add('menu-open'); }
  function close(){ panel.hidden = true; btn.setAttribute('aria-expanded','false'); document.body.classList.remove('menu-open'); }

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
