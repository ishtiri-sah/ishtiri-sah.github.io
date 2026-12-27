#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product out of stock for a month keeps its page and gains alternatives, not a deletion.

Search traffic to a page whose product ran out is an opportunity, not a loss. After 30 days the
page stays where it is and gets a block of up to three available products from the same section
inside a price band around its own last price: ±40%, then ±60% when the tight band has fewer than
three. With nothing in the band the page goes noindex but stays on the site. A product that comes
back loses the block and the noindex on its own.

    python3 build/after-30-days.py [--days 30] [--apply]
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
S, E = '<!--alternatives:start-->', '<!--alternatives:end-->'
NOTICE = '<!--unavailable-notice-->'
PNUM = re.compile(r'<p class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')
H1 = re.compile(r'<h1[^>]*>([^<]{3,90})</h1>')
READ = re.compile(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4})')
ROBOTS = re.compile(r'<meta name="robots"[^>]*>')

CSS = ('<style>.altbox{border:1px solid #e3e6ea;border-radius:14px;padding:14px 16px;margin:18px 0}'
       '.altbox h2{font-size:1.05rem;margin:0 0 8px}.altbox ul{margin:0;padding-inline-start:18px}'
       '.altbox li{margin:6px 0}</style>')


def money(n):
    return '{:,}'.format(int(n))


def main():
    days = 30
    if '--days' in sys.argv:
        days = int(sys.argv[sys.argv.index('--days') + 1])
    apply = '--apply' in sys.argv
    only = None
    if '--only' in sys.argv:
        only = set(sys.argv[sys.argv.index('--only') + 1].split(','))
    today = datetime.date.today()
    data = json.load(open(DATA, encoding='utf-8'))
    # every page that shows a price and is not out of stock is a candidate alternative
    pool = {}
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('/index.html'):
            continue
        t = open(path, encoding='utf-8').read()
        if 'data-stale="1"' in t:
            continue
        p = PNUM.search(t)
        h = H1.search(t)
        if not p or not h:
            continue
        key = rel[len('prices/'):-len('.html')]
        if key in data:
            continue
        pool[rel] = dict(price=int(p.group(1).replace(',', '')), name=h.group(1).strip(),
                         read=(READ.search(t).group(1) if READ.search(t) else ''))
    blocks = noindex = cleared = 0
    for key, meta in data.items():
        if only and key not in only:
            continue
        rel = 'prices/%s.html' % key
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        since = datetime.date.fromisoformat(meta.get('since', today.isoformat()))
        t = open(path, encoding='utf-8').read()
        t = re.sub(re.escape(S) + '.*?' + re.escape(E), '', t, flags=re.S)
        if (today - since).days < days:
            # the product is back in stock or not due yet: the block and our own noindex both go
            t = re.sub(r'<meta name="robots" content="noindex,follow"><!--oos-noindex-->', '', t)
            if apply:
                open(path, 'w', encoding='utf-8').write(t)
            continue
        own = PNUM.search(t)
        if not own:
            continue
        base = int(own.group(1).replace(',', ''))
        section = os.path.dirname(rel)
        picks = []
        for band in (0.40, 0.60):
            picks = [r for r in pool if os.path.dirname(r) == section
                     and abs(pool[r]['price'] - base) <= base * band]
            picks.sort(key=lambda r: abs(pool[r]['price'] - base))
            if len(picks) >= 3:
                break
        if picks:
            items = ''.join('<li><a href="/%s">%s</a> — <b>%s جنيه</b>%s</li>'
                            % (r, pool[r]['name'], money(pool[r]['price']),
                               (' · مقروء %s' % pool[r]['read']) if pool[r]['read'] else '')
                            for r in picks[:3])
            block = S + CSS + ('<div class="altbox"><h2>بدائل متاحة في نفس القسم</h2><ul>%s</ul></div>'
                               % items) + E
            t = t.replace(NOTICE, NOTICE + block, 1) if NOTICE in t else t
            if S not in t:
                t = re.sub(r'(</h1>)', r'\1' + block, t, count=1)
            blocks += 1
            t = re.sub(r'<meta name="robots" content="noindex,follow"><!--oos-noindex-->', '', t)
        else:
            if 'oos-noindex' not in t:
                t = re.sub(r'(<head[^>]*>)',
                           r'\1<meta name="robots" content="noindex,follow"><!--oos-noindex-->', t, count=1)
                noindex += 1
        if apply:
            open(path, 'w', encoding='utf-8').write(t)
    print('after %d days: %d pages with an alternatives block · %d set to noindex · %d not due yet%s'
          % (days, blocks, noindex, len(data) - blocks - noindex, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
