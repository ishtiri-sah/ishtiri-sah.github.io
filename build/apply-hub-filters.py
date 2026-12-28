#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put search, store filter and sorting on the index tables.

    python3 build/apply-hub-filters.py [--apply]

Every row gets data-n (name), data-s (store), data-p (price) and data-d (read date), and the
table gets a toolbar above it. Without JavaScript the table stays exactly as it is: nothing is
hidden and nothing moves. The pages are listed in PAGES, not globbed, so this only ever touches
the indexes it was meant for.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGES = open(os.path.join(ROOT, 'build', 'data', 'hub-pages.txt'), encoding='utf-8').read().split()
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6, 'يوليو': 7,
          'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
MARK = '<!--hubfilters-->'

TOOLBAR = (MARK +
 '<div class="hubf">'
 '<input id="hfq" type="search" placeholder="دوّر بالاسم أو الماركة" aria-label="بحث في الجدول">'
 '<select id="hfs" aria-label="المتجر"><option value="">كل المتاجر</option></select>'
 '<select id="hfo" aria-label="الترتيب">'
 '<option value="">الترتيب الأصلي</option>'
 '<option value="p-asc">السعر: الأقل الأول</option>'
 '<option value="p-desc">السعر: الأعلى الأول</option>'
 '<option value="d-desc">الأحدث قراية</option>'
 '<option value="n-asc">الاسم</option></select>'
 '<span id="hfc" class="hfc"></span></div>')

STYLE = ('<style>.hubf{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:14px 0}'
 '.hubf input,.hubf select{font:inherit;padding:8px 10px;border:1px solid #cfd8d3;border-radius:8px;'
 'background:#fff;color:#123}'
 '.hubf input{flex:1 1 220px;min-width:180px}'
 '.hubf .hfc{font-size:14px;opacity:.7}'
 '.cmp tr[hidden]{display:none}</style>')

SCRIPT = """<script>(function(){
var tables=[].slice.call(document.querySelectorAll('table.cmp'));
if(!tables.length)return;
var q=document.getElementById('hfq'),fs=document.getElementById('hfs'),
    fo=document.getElementById('hfo'),fc=document.getElementById('hfc');
if(!q||!fs||!fo)return;
var groups=tables.map(function(t){return t.tBodies[0]?[].slice.call(t.tBodies[0].rows):[];});
var all=[].concat.apply([],groups),seen={};
all.forEach(function(r){var s=r.getAttribute('data-s')||'';if(s&&!seen[s]){seen[s]=1;
  var o=document.createElement('option');o.value=s;o.textContent=s;fs.appendChild(o);}});
function apply(){
  var term=(q.value||'').trim().toLowerCase(),store=fs.value,order=fo.value,n=0;
  all.forEach(function(r){
    var hay=(r.getAttribute('data-n')||'')+' '+(r.getAttribute('data-nl')||'');
    var ok=(!term||hay.indexOf(term)>-1)&&(!store||r.getAttribute('data-s')===store);
    r.hidden=!ok;if(ok)n++;});
  if(order){
    groups.forEach(function(rows){
      var tb=rows.length?rows[0].parentNode:null;if(!tb)return;
      rows.slice().sort(function(a,b){
        if(order==='n-asc'){return (a.getAttribute('data-n')||'').localeCompare(b.getAttribute('data-n')||'','ar');}
        var x=a.getAttribute('data-'+order.charAt(0)),y=b.getAttribute('data-'+order.charAt(0));
        if(!x&&!y)return 0;if(!x)return 1;if(!y)return -1;
        var d=order.slice(-3)==='asc'?1:-1;
        return (parseFloat(x)-parseFloat(y))*d;
      }).forEach(function(r){tb.appendChild(r);});
    });
  }
  tables.forEach(function(t){
    var tb=t.tBodies[0];if(!tb)return;
    var vis=[].slice.call(tb.rows).some(function(r){return !r.hidden;});
    t.hidden=!vis;
    var prev=t.previousElementSibling;
    if(prev&&prev.classList&&prev.classList.contains('sec-h'))prev.hidden=!vis;
  });
  fc.textContent=n===all.length?'':('بيبان '+n+' من '+all.length);
}
q.addEventListener('input',apply);fs.addEventListener('change',apply);fo.addEventListener('change',apply);
})();</script>"""

PRICE = re.compile(r'<td class="num">\s*([\d,]+)\s*جنيه')
DATE = re.compile(r'<td>\s*(\d{1,2})\s+(\S+)\s+(\d{4})،\s*([\d:]+)\s*(صباح|مساء)')


STOP = {'com', 'www', 'en', 'ar', 'eg', 'html', 'raneen', 'shop', 'product', 'products',
        'p', 'catalog', 'media', 'cache', 'item', 'buy', 'offer'}


def slug_tokens(slug):
    return {t for t in slug.lower().split('-')
            if len(t) > 1 and t not in STOP and not t.isdigit()}


def latin_key(hub_dir, href, cache, url=''):
    """Latin brand/model tokens from the merchant's own slug and the page's model spans.

    Nothing is transliterated: the tokens come from the store URL and from the Latin text the
    product page already shows, so a shopper typing "anker" or "bosch" finds the row.
    """
    path = os.path.normpath(os.path.join(hub_dir, href))
    if path in cache:
        return cache[path]
    key = ''
    try:
        page = open(os.path.join(ROOT, path), encoding='utf-8').read() if href else ''
    except OSError:
        page = ''
    tokens = set()
    STOP = {'com', 'www', 'en', 'ar', 'eg', 'html', 'raneen', 'samsung', 'shop', 'product',
            'products', 'p', 'catalog', 'media', 'cache'}
    for slug in re.findall(r'https?://[^/"\']+/(?:en|ar)/([a-z0-9\-]{4,})', page):
        for tok in slug.split('-'):
            if len(tok) > 1 and tok not in STOP and not tok.isdigit():
                tokens.add(tok)
    for mdl in re.findall(r'class="mdl"[^>]*>(.*?)</span>', page):
        tokens.update(t.lower() for t in re.findall(r'[A-Za-z][A-Za-z0-9\-]{1,20}', re.sub(r'<[^>]+>', ' ', mdl)))
    h1 = re.search(r'<h1.*?</h1>', page, re.S)
    if h1:
        tokens.update(t.lower() for t in re.findall(r'[A-Za-z][A-Za-z0-9\-]{1,20}',
                                                    re.sub(r'<[^>]+>', ' ', h1.group(0))))
    # the affiliate link is the second source: its slug names the product even when our own page
    # does not exist yet, so the row is still findable in Latin
    if url:
        for slug in re.findall(r'/(?:en|ar)/([a-z0-9\-]{4,})', url):
            tokens |= slug_tokens(slug)
    # the section's own English words, the ones the store writes in its slug
    tokens |= slug_tokens(hub_dir.rstrip('/').split('/')[-1])
    key = ' '.join(sorted(t for t in tokens if len(t) > 1 and t not in STOP))
    cache[path] = key
    return key


def tag_rows(tbody, hub_dir='', cache=None):
    out, n = [], 0
    for row in re.findall(r'<tr\b[^>]*>.*?</tr>', tbody, re.S):
        body = re.sub(r'^<tr\b[^>]*>', '', row, count=1)
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        name = re.sub(r'<[^>]+>', ' ', cells[0]) if cells else ''
        store = re.sub(r'<[^>]+>', ' ', cells[1]).strip() if len(cells) > 1 else ''
        pm = PRICE.search(row)
        price = pm.group(1).replace(',', '') if pm else ''
        dm = DATE.search(row)
        date = ''
        if dm and dm.group(2) in MONTHS:
            date = '%s-%02d-%02dT%s' % (dm.group(3), MONTHS[dm.group(2)], int(dm.group(1)), dm.group(4))
        attrs = ' data-n="%s" data-s="%s" data-p="%s" data-d="%s"' % (
            re.sub(r'\s+', ' ', name).strip().replace('"', '&quot;').lower(),
            store.replace('"', '&quot;'), price, date)
        nl = ''
        if cache is not None:
            # the row's own product link: a bare file name, never a nav link like ../../index.html
            link = re.search(r'href="((?:\.\./)*(?:[a-z0-9][a-z0-9\-]*/)*[a-z0-9][a-z0-9\-]*\.html)"', body)
            ext = re.search(r'href="(https?://[^"]+)"', body)
            if link or ext:
                nl = latin_key(hub_dir, link.group(1) if link else '',
                               cache, ext.group(1) if ext else '')
        out.append('<tr' + attrs + ' data-nl="%s">' % nl.replace('"', '&quot;') + body)
        n += 1
    return '\n'.join(out), n


def main():
    done = 0
    cache = {}
    for page in PAGES:
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        s = open(path, encoding='utf-8').read()
        s = re.sub(re.escape(MARK) + r'.*?</div>', '', s, flags=re.S)
        s = s.replace(STYLE, '')
        s = re.sub(r'<script>\(function\(\)\{\nvar tables=.*?</script>', '', s, flags=re.S)
        s = re.sub(r'<script>\(function\(\)\{\nvar t=document\.querySelector.*?</script>', '', s, flags=re.S)

        def repl(m):
            rows, _ = tag_rows(m.group(2), os.path.dirname(page), cache)
            return m.group(1) + '\n' + rows + '\n' + m.group(3)

        s, count = re.subn(r'(<table class="cmp">.*?<tbody>)(.*?)(</tbody>)', repl, s, flags=re.S)
        if not count:
            continue
        first = s.find('<table class="cmp">')
        s = s[:first] + STYLE + TOOLBAR + s[first:]
        last = s.rfind('</table>') + len('</table>')
        s = s[:last] + SCRIPT + s[last:]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
        done += 1
    print('hub filters %s: %d pages' % ('written' if APPLY else 'would write', done))
    return 0


if __name__ == '__main__':
    sys.exit(main())
