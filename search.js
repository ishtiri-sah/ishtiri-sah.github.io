/* Header search: the box that stays with you while you scroll.
   Loads search-index.json on first use (not on page load), so a page pays nothing
   for it until someone searches. Progressive: if anything here fails, the rest of
   the page is untouched. */
(function () {
  var btn = document.querySelector('.hs-btn');
  var panel = document.querySelector('.hs');
  if (!btn || !panel) return;
  var input = panel.querySelector('#hsq');
  var out = panel.querySelector('#hsr');
  var veil = document.querySelector('.hs-veil');
  var idx = null;
  var loading = false;

  // site root as seen from this page: the script tag's own src carries the depth
  var me = document.currentScript || (function () {
    var s = document.querySelectorAll('script[src$="search.js"]');
    return s[s.length - 1];
  })();
  var root = me ? me.getAttribute('src').replace(/search\.js.*$/, '') : '';

  function norm(s) {
    return (s || '').toLowerCase()
      .replace(/[\u064B-\u0652]/g, '')
      .replace(/[أإآ]/g, 'ا')
      .replace(/ى/g, 'ي')
      .replace(/ة/g, 'ه')
      .replace(/\s+/g, ' ').trim();
  }

  function load(cb) {
    if (idx) return cb();
    if (loading) return;
    loading = true;
    var x = new XMLHttpRequest();
    x.open('GET', root + 'search-index.json');
    x.onload = function () {
      try { idx = JSON.parse(x.responseText); } catch (e) { idx = []; }
      loading = false;
      cb();
    };
    x.onerror = function () { idx = []; loading = false; cb(); };
    x.send();
  }

  function run() {
    var v = norm(input.value);
    if (!v) { out.innerHTML = ''; return; }
    load(function () {
      var hits = idx.filter(function (o) { return norm(o.t + ' ' + o.k).indexOf(v) > -1; }).slice(0, 6);
      out.innerHTML = hits.length
        ? hits.map(function (o) { return '<a href="' + root + o.u + '">' + o.t + '</a>'; }).join('')
        : '<div class="none">مفيش نتيجة للكلمة دي. جرّب كلمة أعم، زي: موبايل، قلاية، تكييف.</div>';
    });
  }

  function open() {
    panel.hidden = false;
    if (veil) veil.hidden = false;
    document.body.classList.add('hs-open');
    btn.setAttribute('aria-expanded', 'true');
    input.focus();
    run();
  }
  function close() {
    panel.hidden = true;
    if (veil) veil.hidden = true;
    document.body.classList.remove('hs-open');
    btn.setAttribute('aria-expanded', 'false');
  }

  btn.addEventListener('click', function (e) {
    e.preventDefault();
    panel.hidden ? open() : close();
  });
  input.addEventListener('input', run);
  input.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  if (veil) veil.addEventListener('click', close);
  document.addEventListener('click', function (e) {
    if (panel.hidden) return;
    if (e.target.closest('.hs') || e.target.closest('.hs-btn')) return;
    close();
  });
})();
