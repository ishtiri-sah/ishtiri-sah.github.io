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

  // every word has to appear somewhere in the entry; the title counts for more
  // people type the brand in Latin, the pages write it in Arabic
  var BRANDS = {
    hp: ['اتش بي', 'hp'], lg: ['ال جي', 'lg'], dell: ['ديل', 'dell'],
    lenovo: ['لينوفو', 'lenovo'], asus: ['اسوس', 'asus'], acer: ['ايسر', 'acer'],
    anker: ['انكر', 'anker'], tefal: ['تيفال', 'tefal'], philips: ['فيليبس', 'philips'],
    samsung: ['سامسونج', 'samsung'], huawei: ['هواوي', 'huawei'], xiaomi: ['شاومي', 'xiaomi'],
    bosch: ['بوش', 'bosch'], fresh: ['فريش', 'fresh'], tornado: ['تورنيدو', 'tornado'],
    laptop: ['لابتوب', 'لاب توب', 'كمبيوتر'], mobile: ['موبايل', 'هاتف']
  };

  // spelling and plural variants people actually type: تليفزيون/تلفزيون, غسالات/غسالة, موبيل/موبايل
  var SPELL = { 'تليفزيون': 'تلفزيون', 'موبيل': 'موبايل', 'لاب': 'لابتوب', 'توب': 'لابتوب',
                'لاب توب': 'لابتوب', 'كمبيوتر': 'لابتوب', 'بوتجاز': 'بوتاجاز', 'ثلاجه': 'ثلاجة' };

  function variants(w) {
    var v = [w];
    if (SPELL[w]) v.push(SPELL[w]);
    if (w.indexOf('ال') === 0 && w.length > 4) v.push(w.slice(2));
    if (/ات$/.test(w) && w.length >= 6) { var st = w.slice(0, -2); v.push(st, st + 'ه'); }
    if (/(ون|ين)$/.test(w) && w.length >= 7) v.push(w.slice(0, -2));
    return v;
  }

  function expand(toks) {
    var out = [];
    for (var i = 0; i < toks.length; i++) {
      var alts = (BRANDS[toks[i]] || [toks[i]]).slice();
      var extra = variants(toks[i]);
      for (var j = 0; j < extra.length; j++) if (alts.indexOf(extra[j]) < 0) alts.push(extra[j]);
      out.push(alts);
    }
    return out;
  }

  // the URL slug carries the brand and model in Latin letters ("anker-soundcore-r50i"),
  // which the Arabic title does not always repeat
  function slug(o) {
    return norm((o.u || '').replace(/\.html$/, '').replace(/[-_\/]+/g, ' '));
  }

  function score(o, groups, idf) {
    var t = norm(o.t), k = norm(o.k + ' ' + (o.a || '') + ' ' + slug(o)), total = 0;
    for (var i = 0; i < groups.length; i++) {
      var alts = groups[i], best = -1;
      for (var j = 0; j < alts.length; j++) {
        var w = alts[j], weight = idf[w] || 1;
        if (t.indexOf(w) > -1) best = Math.max(best, 12 * weight);
        else if (k.indexOf(w) > -1) best = Math.max(best, 4 * weight);
      }
      if (best < 0) return -1;
      total += best;
    }
    return total;
  }

  // a word that appears in many entries says less about which page you want
  function weights(toks) {
    var idf = {};
    for (var n = 0; n < toks.length; n++) {
      var w = toks[n], df = 0;
      for (var i = 0; i < idx.length; i++) {
        if (norm(idx[i].t + ' ' + idx[i].k + ' ' + slug(idx[i])).indexOf(w) > -1) df++;
      }
      idf[w] = 1 / (1 + Math.log(1 + df));
    }
    return idf;
  }

  function sections() {
    var out = [];
    for (var i = 0; i < idx.length; i++) {
      if (idx[i].u && /\/$/.test(idx[i].u) && idx[i].t.indexOf('أسعار') === 0) out.push(idx[i]);
    }
    return out.slice(0, 8);
  }

  function suggest(toks) {
    var seen = {}, words = [];
    for (var i = 0; i < idx.length && words.length < 6; i++) {
      var all = norm(idx[i].t + ' ' + idx[i].k).split(' ');
      for (var j = 0; j < all.length; j++) {
        var w = all[j];
        if (w.length < 3 || seen[w]) continue;
        for (var n = 0; n < toks.length; n++) {
          if (toks[n].length >= 3 && w.indexOf(toks[n].slice(0, 3)) === 0) { seen[w] = 1; words.push(w); break; }
        }
      }
    }
    return words;
  }

  function run() {
    var v = norm(input.value);
    if (!v) { out.innerHTML = ''; return; }
    var toks = v.split(' ').filter(function (w) { return w.length > 1 || w.length === 1; });
    load(function () {
      var groups = expand(toks), idf = weights(toks), hits = [];
      for (var i = 0; i < idx.length; i++) {
        var sc = score(idx[i], groups, idf);
        if (sc >= 0) hits.push([sc, idx[i]]);
      }
      hits.sort(function (a, b) { return b[0] - a[0]; });
      hits = hits.slice(0, 6);
      if (hits.length) {
        out.innerHTML = hits.map(function (h) {
          return '<a href="' + root + h[1].u + '">' + h[1].t + '</a>';
        }).join('');
        return;
      }
      // nothing matches every word: show what matches the rarest one, labelled honestly
      var rare = toks.slice().sort(function (a, b) { return (idf[a] || 1) - (idf[b] || 1); })[0];
      var near = [];
      if (rare) {
        for (var n = 0; n < idx.length; n++) {
          if (norm(idx[n].t + ' ' + idx[n].k).indexOf(rare) > -1) near.push(idx[n]);
          if (near.length === 4) break;
        }
      }
      if (near.length) {
        var secA = sections();
        out.innerHTML = '<div class="none">مفيش نتيجة لـ«' + input.value + '». أقرب نتائج:</div>' +
          near.map(function (o) { return '<a href="' + root + o.u + '">' + o.t + '</a>'; }).join('') +
          (secA.length ? '<div class="none-secs">' + secA.map(function (x) {
            return '<a href="' + root + x.u + '">' + x.t + '</a>';
          }).join('') + '</div>' : '');
        return;
      }
      var ws = suggest(toks), secs = sections(), html = '';
      html += '<div class="none">مفيش نتيجة لـ«' + input.value + '».';
      if (ws.length) html += ' جرّب: ' + ws.map(function (w) { return '<b>' + w + '</b>'; }).join(' · ');
      html += '</div>';
      if (secs.length) {
        html += '<div class="none-secs">' + secs.map(function (s) {
          return '<a href="' + root + s.u + '">' + s.t + '</a>';
        }).join('') + '</div>';
      }
      out.innerHTML = html;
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
