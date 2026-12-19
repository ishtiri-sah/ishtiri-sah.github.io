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
var t=document.querySelector('table.cmp');if(!t)return;
var tb=t.tBodies[0],q=document.getElementById('hfq'),fs=document.getElementById('hfs'),
    fo=document.getElementById('hfo'),fc=document.getElementById('hfc');
if(!tb||!q||!fs||!fo)return;
var rows=[].slice.call(tb.rows),seen={};
rows.forEach(function(r){var s=r.getAttribute('data-s')||'';if(s&&!seen[s]){seen[s]=1;
  var o=document.createElement('option');o.value=s;o.textContent=s;fs.appendChild(o);}});
function apply(){
  var term=(q.value||'').trim().toLowerCase(),store=fs.value,order=fo.value,n=0;
  rows.forEach(function(r){
    var ok=(!term||(r.getAttribute('data-n')||'').indexOf(term)>-1)&&(!store||r.getAttribute('data-s')===store);
    r.hidden=!ok;if(ok)n++;});
  if(order){
    var sorted=rows.slice().sort(function(a,b){
      if(order==='n-asc'){return (a.getAttribute('data-n')||'').localeCompare(b.getAttribute('data-n')||'','ar');}
      var x=a.getAttribute('data-'+(order.charAt(0))),y=b.getAttribute('data-'+(order.charAt(0)));
      if(!x&&!y)return 0;if(!x)return 1;if(!y)return -1;
      var d=order.slice(-3)==='asc'?1:-1;
      return (parseFloat(x)-parseFloat(y))*d;});
    sorted.forEach(function(r){tb.appendChild(r);});
  }
  fc.textContent=n===rows.length?'':('بيبان '+n+' من '+rows.length);
}
q.addEventListener('input',apply);fs.addEventListener('change',apply);fo.addEventListener('change',apply);
})();</script>"""

PRICE = re.compile(r'<td class="num">\s*([\d,]+)\s*جنيه')
DATE = re.compile(r'<td>\s*(\d{1,2})\s+(\S+)\s+(\d{4})،\s*([\d:]+)\s*(صباح|مساء)')


def tag_rows(tbody):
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
        out.append('<tr' + attrs + '>' + body)
        n += 1
    return '\n'.join(out), n


def main():
    done = 0
    for page in PAGES:
        path = os.path.join(ROOT, page)
        s = open(path, encoding='utf-8').read()
        s = re.sub(re.escape(MARK) + r'.*?</div>', '', s, flags=re.S)
        s = s.replace(STYLE, '')
        s = re.sub(r'<script>\(function\(\)\{\nvar t=document\.querySelector.*?</script>', '', s, flags=re.S)
        m = re.search(r'<table class="cmp">.*?<tbody>(.*?)</tbody>', s, re.S)
        if not m:
            continue
        rows, n = tag_rows(m.group(1))
        s = s[:m.start(1)] + '\n' + rows + '\n' + s[m.end(1):]
        table_at = s.find('<table class="cmp">')
        s = s[:table_at] + STYLE + TOOLBAR + s[table_at:]
        end = s.find('</table>', table_at) + len('</table>')
        s = s[:end] + SCRIPT + s[end:]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
        done += 1
    print('hub filters %s: %d pages' % ('written' if APPLY else 'would write', done))
    return 0


if __name__ == '__main__':
    sys.exit(main())
