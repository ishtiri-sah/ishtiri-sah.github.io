#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""سجل قراءة لصفحات المقالات (c*.html): كل سعر في جدول بيقى له صف في build/data/price-history.jsonl.

صفحات الأقسام بتاخد صفوفها من refresh-prices.py وقت القراءة الحقيقية. صفحات المقالات مكانش
ليها سجل خالص، فأي تاريخ في جدول فيها محدش يقدر يتأكد منه. السكربت ده بيقرا جداول المقال
ويكتب صف لكل صف سعر: الصفحة، الموديل، المتجر، القيمة، ووقت القراية المكتوب في الصفحة نفسها.

السكربت مش بيعدّل أي صفحة: بيكتب في ملف السجل بس، وبيتخطى أي صف مسجّل قبل كده.

    python3 build/log-article-reads.py c91.html [--apply] [--verified 2026-12-21T13:09:00]
    python3 build/log-article-reads.py --all [--apply]

--verified: وقت قراية حقيقية اتعملت النهاردة؛ بيتكتب في الصف كـverified_at.
"""
import datetime
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readlog  # noqa: E402  (one key definition: the gate's)
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
APPLY = '--apply' in sys.argv
ALL = '--all' in sys.argv
VERIFIED = None
if '--verified' in sys.argv:
    VERIFIED = sys.argv[sys.argv.index('--verified') + 1]

MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6, 'يوليو': 7,
          'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
HOST_STORE = [('fresh.com.eg', 'fresh'), ('2b.com.eg', '2b'), ('raneen.com', 'raneen'),
              ('btech.com.eg', 'btech'), ('amazon.eg', 'amazon')]
TAG = re.compile(r'<[^>]+>')
CELL = re.compile(r'<td[^>]*>(.*?)</td>', re.S)
ROW = re.compile(r'<tr[^>]*>(.*?)</tr>', re.S)
TABLE = re.compile(r'<table.*?</table>', re.S)
PRICE_HEAD = re.compile(r'<th[^>]*>([^<]*السعر[^<]*)</th>')
DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


def text(h):
    return re.sub(r'\s+', ' ', TAG.sub(' ', h)).replace('\u00a0', ' ').strip()


def page_date(html):
    """تاريخ ووقت القراية المكتوبين في الصفحة نفسها: «الأسعار مقروءة 21 ديسمبر 2026، 10:27 ص»."""
    m = re.search(r'مقروءة?\s+(\d{1,2})\s+(\w+)\s+(\d{4})(?:[،,]\s*(\d{1,2}):(\d{2})\s*([صم]))?', html)
    if not m:
        return None
    day, mon, year = int(m.group(1)), MONTHS.get(m.group(2)), int(m.group(3))
    if not mon:
        return None
    hh, mm = (int(m.group(4)), int(m.group(5))) if m.group(4) else (0, 0)
    if m.group(6) == 'م' and hh < 12:
        hh += 12
    if m.group(6) == 'ص' and hh == 12:
        hh = 0
    return '%04d-%02d-%02dT%02d:%02d:00' % (year, mon, day, hh, mm)


def store_of(html):
    for host, name in HOST_STORE:
        m = re.search(r'href="(https://[^"]*' + re.escape(host) + r'[^"]*)"', html)
        if m:
            return name, m.group(1)
    return None, None



_METHODS = None


def method_for(page, model, read_at):
    """How this price was read, from the record that already holds it.

    A row this pass writes is a copy of what the page states, so it inherits the method of the
    read it mirrors. When no record matches, it says `page`: the sentence on the page is the
    source, and that is auditable — it is not a claim that a browser opened the store.
    """
    global _METHODS
    if _METHODS is None:
        _METHODS = {}
        try:
            for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'),
                             encoding='utf-8'):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                key = (r.get('page'), str(r.get('model') or '').strip(), str(r.get('read_at') or ''))
                if r.get('method'):
                    _METHODS[key] = r['method']
        except OSError:
            pass
    return _METHODS.get((page, str(model or '').strip(), str(read_at or '')), 'page')

def rows_of(path, html):
    read_at = page_date(html)
    store, source = store_of(html)
    out = []
    for table in TABLE.findall(html):
        idx = None
        head_row = re.search(r'<tr[^>]*>\s*<th.*?</tr>', table, re.S)
        if head_row:
            cells = [text(h) for h in re.findall(r'<th[^>]*>(.*?)</th>', head_row.group(0), re.S)]
            for i, c in enumerate(cells):
                if 'السعر' in c:
                    idx = i
                    break
        if idx is None:
            continue
        for row in ROW.findall(table):
            cells = [text(c) for c in CELL.findall(row)]
            if len(cells) <= idx:
                continue
            num = re.search(r'\d[\d,]*(?:\.\d+)?', cells[idx].translate(DIGITS))
            if not num:
                continue
            try:
                value = float(num.group(0).replace(',', ''))
            except ValueError:
                continue
            out.append({
                'page': path,
                'model': cells[0],
                'store': store,
                'price': int(value) if value == int(value) else value,
                'was': None,
                'available': None,
                'read_at': read_at,
                'source': source,
                'method': method_for(path, cells[0], read_at),
                'logged_at': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
            })
    return out


MODEL_SEC = re.compile(r'<section class="model".*?</section>', re.S)
STAMP = re.compile(r'(\d{1,2})\s+(\w+)\s+(\d{4})(?:[،,]\s*(\d{1,2}):(\d{2})\s*([صم]))?')


def stamp_date(h):
    m = STAMP.search(text(h))
    if not m:
        return None
    mon = MONTHS.get(m.group(2))
    if not mon:
        return None
    hh, mm = (int(m.group(4)), int(m.group(5))) if m.group(4) else (0, 0)
    if m.group(6) == 'م' and hh < 12:
        hh += 12
    if m.group(6) == 'ص' and hh == 12:
        hh = 0
    return '%04d-%02d-%02dT%02d:%02d:00' % (int(m.group(3)), mon, int(m.group(1)), hh, mm)



def card_links(html):
    """model name -> the store link inside that model's own card.

    The table path reads the page's first store link and used it for every model, so c91's
    11 kW and 13.5 kW rows were written against the 9 kW product URL and card numbers then
    compared the wrong strip with the wrong record (28 Dec).
    """
    out = {}
    for sec in MODEL_SEC.findall(html):
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', sec, re.S)
        if not h3:
            continue
        for host, sname in HOST_STORE:
            m = re.search(r'href="(https://[^"]*' + re.escape(host) + r'[^"]*)"', sec)
            if m:
                out[text(h3.group(1))] = (sname, m.group(1))
                break
    return out

def sections_of(path, html):
    """بلوكات المنتجات في المقال: <section class="model"> فيها اسم + priceline + طابع القراية."""
    out = []
    for sec in MODEL_SEC.findall(html):
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', sec, re.S)
        pl = re.search(r'<div class="priceline">(.*?)</div>', sec, re.S)
        if not h3 or not pl:
            continue
        name = text(h3.group(1))
        b = re.search(r'<b>(.*?)</b>', pl.group(1), re.S)
        if not b:
            continue
        num = re.search(r'\d[\d,]*(?:\.\d+)?', text(b.group(1)).translate(DIGITS))
        if not num:
            continue
        try:
            value = float(num.group(0).replace(',', ''))
        except ValueError:
            continue
        was = re.search(r'<span class="was">(.*?)</span>', pl.group(1), re.S)
        wasnum = None
        if was:
            w = re.search(r'\d[\d,]*(?:\.\d+)?', text(was.group(1)).translate(DIGITS))
            if w:
                wasnum = float(w.group(0).replace(',', ''))
                wasnum = int(wasnum) if wasnum == int(wasnum) else wasnum
        store, source = None, None
        for host, sname in HOST_STORE:
            m2 = re.search(r'href="(https://[^"]*' + re.escape(host) + r'[^"]*)"', pl.group(1))
            if m2:
                store, source = sname, m2.group(1)
                break
        st = re.search(r'<span class="stamp">(.*?)</span>', sec, re.S)
        out.append({
            'page': path,
            'model': name,
            'store': store,
            'price': int(value) if value == int(value) else value,
            'was': wasnum,
            'available': None,
            'read_at': stamp_date(st.group(1)) if st else page_date(html),
            'source': source,
            'method': method_for(path, name, stamp_date(st.group(1)) if st else page_date(html)),
            'logged_at': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
        })
    return out


def main():
    pages = []
    if ALL:
        pages = sorted(p for p in os.listdir(ROOT) if re.match(r'c\d+\.html$', p))
    else:
        pages = [a for a in sys.argv[1:] if a.endswith('.html')]
    if not pages:
        print('usage: log-article-reads.py c91.html [--apply] | --all [--apply]')
        return 1

    seen = set()
    if os.path.exists(LOG):
        for line in open(LOG, encoding='utf-8'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            seen.add(readlog.key(r))

    new, skipped, nodate = [], 0, []
    for p in pages:
        html = open(os.path.join(ROOT, p), encoding='utf-8').read()
        rows = rows_of(p, html) + sections_of(p, html)
        links = card_links(html)
        for r in rows:
            hit = links.get((r.get('model') or '').strip())
            if hit:
                r['store'], r['source'] = hit
        if re.match(r'c\d+\.html$', p):
            # on a comparison page a price belongs to a model. A row with no model cannot be
            # bound to a card, and card numbers then pairs it with the wrong one (c91, 28 Dec).
            rows = [r for r in rows if (r.get('model') or '').strip()]
        if not rows:
            continue
        if not rows[0]['read_at']:
            # A page that states no read date has no read to log: writing a row anyway gives the
            # history a date the page never claimed, and four gates then disagree with each other
            # (history blocks · duplicate reads · change claims · price history block, 28 Dec).
            nodate.append(p)
            continue
        for r in rows:
            key = readlog.key(r)
            if key in seen:
                skipped += 1
                continue
            seen.add(key)
            if not r.get('read_at'):
                # a row with no date is not a read: it cannot be attributed to any day, and the
                # history gates count it as a duplicate of the dated row that follows (28 Dec)
                nodate.append(p)
                continue
            if VERIFIED:
                r['verified_at'] = VERIFIED
            new.append(r)

    for r in new:
        print('%-8s %-42s %-9s %s  %s' % (r['page'], r['model'][:42], r['store'] or '-',
                                          r['price'], r['read_at'] or 'بدون تاريخ'))
    print('%d pages · %d new rows · %d already logged · %d skipped:no-date'
          % (len(pages), len(new), skipped, len(nodate)))
    if nodate:
        print('بلا تاريخ مقروء في الصفحة: %s' % ', '.join(nodate))
    if APPLY:
        kept, pruned = [], 0
        if os.path.exists(LOG):
            for line in open(LOG, encoding='utf-8'):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if not r.get('read_at'):
                    pruned += 1
                    continue
                kept.append(r)
        kept.extend(new)
        with open(LOG, 'w', encoding='utf-8') as f:
            for r in kept:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        print('written to %s (%d row(s) · %d undated row(s) pruned)'
              % (os.path.relpath(LOG, ROOT), len(kept), pruned))
    return 0


if __name__ == '__main__':
    sys.exit(main())
