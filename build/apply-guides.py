#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The buying guides: real prices with the day each was read, and a reason per device.

A guide is not a price table with a headline. Each device says who it is for and who should not
buy it, every price carries the date it was read, and the ranking rule is stated on the page.

Copy lives in build/data/guides.json. This pass only renders it with the site's own shell, so the
page matches every other page and nothing is hand-edited.

    python3 build/apply-guides.py [--apply]
"""
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DATA = os.path.join(ROOT, 'build', 'data', 'guides.json')

spec = importlib.util.spec_from_file_location('bp', os.path.join(ROOT, 'build', 'build-prices.py'))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)


def egp(n):
    return '{:,}'.format(n)


def read_time(path):
    """The read date a device page states, so the guide can never date a price differently."""
    try:
        t = open(os.path.join(ROOT, path), encoding='utf-8').read()
    except OSError:
        return ''
    m = re.search(r'مقروء\s+(\d{1,2}\s+\S+\s+\d{4})', t)
    return m.group(1) if m else ''


def card(n, it):
    page_read = read_time(it['page'])
    read = page_read or it['read']
    return ('<article class="gitem" id="g%d">'
            '<div class="ghead"><span class="grank">%d</span>'
            '<h2><a href="%s">%s</a></h2></div>'
            '<p class="gprice"><b>%s جنيه</b> على %s · <span class="gread">مقروء %s</span></p>'
            '<p class="gspec">%s</p>'
            '<p class="gwhy">%s</p>'
            '<p class="gwho"><b>لمين:</b> %s <b>ومين مايشتريهوش:</b> %s</p>'
            '<p class="glink"><a href="%s">السعر والمواصفات كاملة</a></p>'
            '</article>'
            % (n, n, it['page'], it['name'], egp(it['price']), it['store'], read,
               it['spec'], it['why'], it['for_who'], it['not_for'], it['page']))


def table(items):
    rows = ''.join('<tr><td>%d</td><td><a href="%s">%s</a></td><td>%s جنيه</td><td>%s</td></tr>'
                   % (n, it['page'], it['name'], egp(it['price']), it['read'])
                   for n, it in enumerate(items, 1))
    return ('<div class="sec-h"><h2>الأسعار كلها في جدول</h2></div>'
            '<table><thead><tr><th>#</th><th>الجهاز</th><th>السعر</th><th>مقروء</th></tr></thead>'
            '<tbody>' + rows + '</tbody></table>')


CSS = """<style>
.gitem{border:1px solid #e3e3e3;border-radius:14px;padding:16px 18px;margin:14px 0;background:#fff}
.ghead{display:flex;gap:10px;align-items:baseline}
.grank{font-weight:700;color:#0b6e4f;min-width:22px}
.gitem h2{font-size:1.12rem;margin:0}
.gprice{margin:8px 0 4px}
.gread{color:#555}
.gspec{color:#444;font-size:.92rem;margin:4px 0 8px}
.gwhy{margin:8px 0}
.gwho{margin:8px 0;font-size:.95rem}
</style>"""


def page(g):
    title = g['title'] + ' | اشتري صح'
    head = bp.head(title, g['desc'], '/' + g['path'], 0, extra_ld='', noindex=False)
    body = [bp.header(0, 'دليل شراء'),
            '<div class="wrap">',
            '<p class="crumb"><a href="index.html">الرئيسية</a> / <a href="prices/">الأسعار</a> / دليل شراء</p>',
            '<h1>%s</h1>' % g['h1'],
            '<p class="sub kick">%s</p>' % g['kicker'],
            '<p class="sub lede">%s</p>' % g['lede'],
            '<div class="sec-h"><h2>قبل ما تختار</h2></div>',
            ''.join('<p>%s</p>' % p for p in g['intro']),
            CSS,
            '<div class="sec-h"><h2>%s</h2></div>' % g['how']['h'],
            '<ul>' + ''.join('<li><b>%s:</b> %s</li>' % (h, t) for h, t in g['how']['bullets']) + '</ul>',
            '<div class="sec-h"><h2>العشرة بالترتيب</h2></div>',
            ''.join(card(n, it) for n, it in enumerate(g['items'], 1)),
            table(g['items']),
            '<div class="sec-h"><h2>الترتيب بيتحدّث</h2></div>',
            ''.join('<p>%s</p>' % p for p in g['closing']),
            bp.footer(0),
            '</body></html>']
    return head + '\n'.join(body)


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    guides = data['guides'] if isinstance(data, dict) and 'guides' in data else [data]
    for g in guides:
        out = os.path.join(ROOT, g['path'])
        html = page(g)
        if APPLY:
            open(out, 'w', encoding='utf-8').write(html)
        print('guide %s: %d devices, %d words, %s'
              % (g['path'], len(g['items']),
                 len(re.sub(r'<[^>]+>', ' ', html).split()),
                 'written' if APPLY else 'not written'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
