#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One page a month: what moved, what did not, with both read dates on every row.

Main, 23 Dec: the December page is the most linkable thing on the site, so it becomes a standing
reference and every month gets its own page from the same data - the archive itself is the asset.

    python3 build/price-story.py --month 2026-12 [--apply]

Reads build/data/price-history.jsonl (product pages only, comparison pages excluded), compares the
first and the last read inside the month, and writes prices-moves-<month>-<year>.html using the
December page as the shell. Never invents a number: every price and both dates come from a read.
"""
import argparse
import collections
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
EN_REV = {}
EN = {1: 'january', 2: 'february', 3: 'march', 4: 'april', 5: 'may', 6: 'june',
      7: 'july', 8: 'august', 9: 'september', 10: 'october', 11: 'november', 12: 'december'}
EN_REV = {v: k for k, v in EN.items()}
MONTH_NAMES = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
               7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
SHELL = 'prices-moves-december-2026.html'
TOP = 10


def rows_for(month):
    hist = collections.defaultdict(list)
    for line in open('build/data/price-history.jsonl', encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        page, price, at = o.get('page') or '', o.get('price'), o.get('read_at') or ''
        if not page.startswith('prices/') or page.endswith('index.html'):
            continue
        if not price or not at.startswith(month):
            continue
        hist[page].append((at, price))
    return hist


def name_of(page):
    text = open(page, encoding='utf-8').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
    name = html.unescape(re.sub('<[^>]+>', '', m.group(1))) if m else os.path.basename(page)[:-5]
    name = re.sub(r'^سعر\s+', '', name)
    name = re.sub(r'\s*في مصر\s*$', '', name)
    return re.sub(r'\s+', ' ', name)[:64]


def has_arabic(name):
    return any('\u0600' <= ch <= '\u06ff' for ch in name)


def money(value):
    return '{:,}'.format(int(round(value)))


def day(at, month):
    d = int(at[8:10])
    return '%d %s' % (d, MONTH_NAMES[int(month[5:7])])


def table(items, month):
    out = []
    for m in items:
        out.append('<tr><td><a href="%s">%s</a></td><td>%s</td><td>%s</td><td>%d%%</td><td>%s ← %s</td></tr>'
                   % (m['page'], html.escape(m['name']), money(m['old']), money(m['new']),
                      abs(m['pct']), day(m['d0'], month), day(m['d1'], month)))
    return ''.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--month', required=True)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    month = args.month
    hist = rows_for(month)
    total = len(hist)
    multi = {p: v for p, v in hist.items() if len(v) > 1}
    moves = []
    for page, reads in multi.items():
        reads.sort()
        (d0, p0), (d1, p1) = reads[0], reads[-1]
        if p0 == p1:
            continue
        name = name_of(page)
        if not has_arabic(name):
            # a page whose headline is only a model code is not a product a reader can name
            continue
        moves.append(dict(page=page, name=name, old=p0, new=p1, d0=d0, d1=d1,
                          delta=p1 - p0, pct=(p1 - p0) / p0 * 100))
    down = [m for m in moves if m['delta'] < 0]
    up = [m for m in moves if m['delta'] > 0]
    print('%s: %d product pages read, %d read twice or more, %d moved (%d down, %d up)'
          % (month, total, len(multi), len(moves), len(down), len(up)))
    if not args.apply:
        print('[dry run] would write prices-moves-%s-%s.html' % (EN[int(month[5:7])], month[:4]))
        return 0
    shell = open(SHELL, encoding='utf-8').read()
    month_name = MONTH_NAMES[int(month[5:7])]
    year = month[:4]
    slug = 'prices-moves-%s-%s.html' % (EN[int(month[5:7])], year)
    url = 'https://ishtiri-sah.github.io/' + slug
    title = 'أسعار %s %s في مصر: إيه اللي غلي وإيه اللي رخص | اشتري صح' % (month_name, year)
    desc = ('قرأنا %s صفحة منتج في %s %s: %d منتج بس غيّر سعره، %d نزل و%d طلع. القائمة بأرقامها '
            'وتواريخ القراءة.' % ('{:,}'.format(total), month_name, year, len(moves), len(down), len(up)))
    i, j = shell.find('<article'), shell.find('</article>') + len('</article>')
    article = shell[i:j]
    article = re.sub(r'<h1>.*?</h1>', '<h1>أسعار %s: إيه اللي غلي وإيه اللي رخص</h1>' % month_name, article, count=1, flags=re.S)
    article = re.sub(r'(<div class="verdict">).*?(</div>\s*<p>)',
                     lambda m: m.group(1) + '<h2>الخلاصة في سطرين</h2><ul><li><span class="who">الأغلبية ثابتة:</span> من %s منتج قرأناه في %s، %s فضلوا بنفس السعر.</li><li><span class="who">اللي اتحرك:</span> %d منتج غيّر سعره — <b>%d نزل</b> و<b>%d طلع</b>.</li></ul>' % (
                         '{:,}'.format(total), month_name, '{:,}'.format(total - len(moves)), len(moves), len(down), len(up)) + m.group(2),
                     article, count=1, flags=re.S)
    article = re.sub(r'(<h2>إيه اللي رخص</h2>\s*<div class="tw"><table class="cmp"><thead><tr>.*?</thead><tbody>).*?(</tbody>)',
                     lambda m: m.group(1) + table(sorted(down, key=lambda x: x['pct'])[:TOP], month) + m.group(2),
                     article, count=1, flags=re.S)
    article = re.sub(r'(<h2>إيه اللي غلي</h2>\s*<div class="tw"><table class="cmp"><thead><tr>.*?</thead><tbody>).*?(</tbody>)',
                     lambda m: m.group(1) + table(sorted(up, key=lambda x: -x['pct'])[:TOP], month) + m.group(2),
                     article, count=1, flags=re.S)
    page = shell[:i] + article + shell[j:]
    page = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, page, count=1, flags=re.S)
    page = re.sub(r'<meta name="description" content="[^"]*"', '<meta name="description" content="%s"' % desc, page, count=1)
    page = re.sub(r'<link rel="canonical" href="[^"]*"', '<link rel="canonical" href="%s"' % url, page, count=1)
    page = page.replace('prices-moves-december-2026.html', slug)
    page = re.sub(r'الباقي \d+ منتج اتغير سعرهم', 'الباقي %d منتج اتغير سعرهم' % len(moves), page, count=1)
    page = re.sub(r'<meta property="og:description" content="[^"]*"',
                  '<meta property="og:description" content="%s"' % desc, page, count=1)
    page = re.sub(r'<meta name="twitter:description" content="[^"]*"',
                  '<meta name="twitter:description" content="%s"' % desc, page, count=1)
    page = re.sub(r'<meta property="og:title" content="[^"]*"',
                  '<meta property="og:title" content="%s"' % title, page, count=1)
    page = re.sub(r'<meta name="twitter:title" content="[^"]*"',
                  '<meta name="twitter:title" content="%s"' % title, page, count=1)
    page = re.sub(r'<meta property="og:url" content="[^"]*"',
                  '<meta property="og:url" content="%s"' % url, page, count=1)
    page = re.sub(r'"headline": "[^"]*"', '"headline": "%s"' % title, page, count=1)
    page = re.sub(r'"description": "[^"]*"', '"description": "%s"' % desc, page, count=1)
    months = sorted(re.findall(r'prices-moves-([a-z]+)-(\d{4})\.html', ' '.join(os.listdir('.'))))
    links = ' · '.join('<a href="prices-moves-%s-%s.html">%s %s</a>' % (m, y, MONTH_NAMES[EN_REV[m]], y)
                       for m, y in months) if months else ''
    archive = '<div class="method"><b>أرشيف الأسعار الشهرية:</b> %s</div>' % links if links else ''
    page = page.replace('<div class="related">', archive + '<div class="related">', 1)
    open(slug, 'w', encoding='utf-8').write(page)
    print('wrote', slug)
    return 0


if __name__ == '__main__':
    sys.exit(main())
