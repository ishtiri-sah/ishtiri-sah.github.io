#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيانات فريدة على الصفحات الأربع اللي جوجل زحفها ورفض يفهرسها.

كل رقم هنا بيتولد من build/data/price-history.jsonl نفسه اللي صفحات المنتجات بتتقري منه،
فمفيش رقم في البلوكات دي مش موجود على صفحة المنتج بتاريخه.

  index.html               «أسعار اتحركت آخر ٧ أيام» — من آخر قرايتين مختلفتين لكل صفحة
  prices/index.html        «تغطية القراءة» + «أحدث ١٠ تغييرات سعر»
  prices/models/index.html «أرخص ٥ وأغلى ٥» بسعرهم وتاريخ قراءتهم

idempotent: البلوك بين العلامتين بيتبني من الأول كل مرة.

    python3 build/strengthen-flagged.py [--apply]
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DAY = '%d %s %d'


def egp(n):
    return '{:,}'.format(int(n))


def reads():
    by = {}
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        p = o.get('page') or ''
        if not p.startswith('prices/') or o.get('price') in (None, ''):
            continue
        by.setdefault(p, []).append(o)
    for p in by:
        by[p].sort(key=lambda o: o['read_at'])
    return by


def title_of(path):
    try:
        t = open(os.path.join(ROOT, path), encoding='utf-8').read()
    except OSError:
        return None
    m = re.search(r'<h1>([^<]+)</h1>', t)
    if not m:
        return None
    h = m.group(1).strip()
    return re.sub(r'^سعر\s+', '', h)


def shown_price(path):
    """The number the page actually shows now: a block may never quote a price the page hides."""
    try:
        t = open(os.path.join(ROOT, path), encoding='utf-8').read()
    except OSError:
        return None
    m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', t)
    return int(m.group(1).replace(',', '')) if m else None


def href(from_page, target):
    rel = os.path.relpath(target, os.path.dirname(from_page) or '.')
    return rel.replace(os.sep, '/')


def moves(by, days=30):
    """Every price change in the window, newest first: a page read twice with the same price is not one."""
    now = datetime.datetime.now()
    out = []
    for p, v in by.items():
        name = title_of(p)
        if not name:
            continue
        shown = shown_price(p)
        for a, b in zip(v, v[1:]):
            if a['price'] == b['price']:
                continue
            d = datetime.datetime.fromisoformat(b['read_at'][:19])
            if now - d > datetime.timedelta(days=days):
                continue
            if shown is None or int(b['price']) != shown:
                continue
            out.append({'page': p, 'name': name, 'old': a['price'], 'new': b['price'], 'at': d,
                        'pct': abs(b['price'] - a['price']) / float(a['price'] or 1)})
    out.sort(key=lambda r: r['at'], reverse=True)
    return out


def biggest(by, n=5):
    """The block never sits empty: when few prices moved this month, show the biggest moves."""
    best = []
    for p, v in by.items():
        if len(v) < 2:
            continue
        last, prev = v[-1], v[-2]
        if last['price'] == prev['price']:
            continue
        name = title_of(p)
        if not name or shown_price(p) != int(last['price']):
            continue
        d = datetime.datetime.fromisoformat(last['read_at'][:19])
        best.append({'page': p, 'name': name, 'old': prev['price'], 'new': last['price'], 'at': d,
                     'pct': abs(last['price'] - prev['price']) / float(prev['price'] or 1)})
    best.sort(key=lambda r: r['pct'], reverse=True)
    return best[:n]


def replace_block(text, mark, html):
    begin, end = '<!--%s-->' % mark, '<!--/%s-->' % mark
    body = begin + html + end
    if begin in text:
        return re.sub(re.escape(begin) + '.*?' + re.escape(end), lambda _: body, text, flags=re.S)
    i = text.find('<footer')
    if i < 0:
        return text
    return text[:i] + body + '\n' + text[i:]


# ---------- c06: the three phones in the comparison, priced and dated ----------
C06 = [('samsung-galaxy-a26-5g', 'سامسونج جالكسي A26 5G'),
       ('realme-16-5g-2b', 'ريلمي 16 5G'),
       (None, 'شاومي ريدمي نوت 14 برو')]


def c06_block(by):
    rows, have = '', []
    for slug, label in C06:
        if not slug:
            rows += ('<tr><td>%s</td><td>مفيش صفحة سعر عندنا ليه لحد دلوقتي</td><td>—</td><td>—</td></tr>'
                     % label)
            continue
        path = 'prices/mobiles/%s.html' % slug
        v = by.get(path)
        shown = shown_price(path)
        if not v or shown is None:
            rows += ('<tr><td>%s</td><td>السعر بيتحدّث، شوفه على صفحة المنتج</td><td>—</td><td>—</td></tr>'
                     % label)
            continue
        last = v[-1]
        d = datetime.datetime.fromisoformat(last['read_at'][:19])
        have.append((shown, label))
        rows += ('<tr><td><a href="%s">%s</a></td><td><b>%s جنيه</b></td><td>%s</td><td><a href="%s">صفحة السعر</a></td></tr>'
                 % (href('c06.html', path), label, egp(shown),
                    DAY % (d.day, list(M)[d.month - 1], d.year), href('c06.html', path)))
    html = ('<div class="sec-h"><h2>السعر عندنا النهاردة</h2></div>'
            '<p>الأرقام دي من صفحات المنتجات اللي بنقراها، وكل رقم جنبه تاريخ قرايته. '
            'الموبايل اللي مكتوب جنبه «مفيش صفحة سعر» إحنا منزلناش له صفحة سعر لسه، '
            'فمش بنخمن رقم.</p>'
            '<table class="cmp"><thead><tr><th>الموبايل</th><th>السعر</th><th>اتقرأ</th><th>عندنا</th>'
            '</tr></thead><tbody>' + rows + '</tbody></table>')
    if len(have) >= 2:
        have.sort()
        lo, hi = have[0], have[-1]
        html += ('<div class="sec-h"><h2>امتى تشتري</h2></div>'
                 '<p>الفرق بين أرخص واحد وأغلاهم عندنا <b>%s جنيه</b> (%s بـ%s جنيه و%s بـ%s جنيه)، '
                 'والتلاتة بمواصفات مختلفة في الشاشة والكاميرا. لو الأولوية أرخص سعر، %s. '
                 'ولو الأولوية مواصفات أحدث، اقرا عمود المواصفات فوق الأول وبعدين شوف صفحة السعر '
                 'بتاريخها — السعر بيتغيّر، والقراية اللي عندنا تاريخها مكتوب.</p>'
                 % (egp(hi[0] - lo[0]), lo[1], egp(lo[0]), hi[1], egp(hi[0]), lo[1]))
    return html


def main():
    by = reads()
    un = json.load(open(DATA, encoding='utf-8')) if os.path.exists(DATA) else {}
    mv = moves(by)
    newest = {p: v[-1] for p, v in by.items()}
    today = datetime.date.today().isoformat()
    changed = 0

    # 1) index.html — the price movements, the thing nobody else has
    page = 'index.html'
    path = os.path.join(ROOT, page)
    shown = mv
    if len(shown) < 5:
        seen_pages = {r['page'] for r in shown}
        shown = shown + [r for r in biggest(by) if r['page'] not in seen_pages][:5 - len(shown)]
    if shown:
        rows = ''.join(
            '<tr><td><a href="%s">%s</a></td><td>%s جنيه</td><td><b>%s جنيه</b></td><td>%s</td></tr>'
            % (href(page, r['page']), r['name'], egp(r['old']), egp(r['new']),
               DAY % (r['at'].day, list(M)[r['at'].month - 1], r['at'].year)) for r in shown[:8])
        html = ('<div class="sec-h"><h2>أسعار اتحركت آخر ٣٠ يوم</h2></div>'
                '<p>دي مش أسعار سمعناها: دي قرايات من صفحات المنتجات نفسها، والسعرين (قبل وبعد) '
                'كل واحد منهم مسجّل بتاريخه على صفحة المنتج. اللي نزل نزل، واللي طلع طلع.</p>'
                '<table class="cmp"><thead><tr><th>المنتج</th><th>كان</th><th>بقى</th><th>اتقرأ</th></tr>'
                '</thead><tbody>' + rows + '</tbody></table>')
        t = open(path, encoding='utf-8').read()
        out = replace_block(t, 'moves-block', html)
        if out != t:
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
            changed += 1
        print('%s: بلوك حركة الأسعار — %d صف' % (page, min(len(shown), 8)))

    # 2) prices/index.html — read coverage + the newest changes
    page = 'prices/index.html'
    path = os.path.join(ROOT, page)
    t = open(path, encoding='utf-8').read()
    have = len(newest)
    today_n = sum(1 for o in newest.values() if o['read_at'][:10] == today)
    stale = sum(1 for o in newest.values()
                if (datetime.datetime.now() - datetime.datetime.fromisoformat(o['read_at'][:19])).days >= 2)
    html = ''
    shown = mv
    if len(shown) < 5:
        seen_pages = {r['page'] for r in shown}
        shown = shown + [r for r in biggest(by) if r['page'] not in seen_pages][:5 - len(shown)]
    if shown:
        rows = ''.join(
            '<tr><td><a href="%s">%s</a></td><td>%s جنيه</td><td><b>%s جنيه</b></td><td>%s</td></tr>'
            % (href(page, r['page']), r['name'], egp(r['old']), egp(r['new']),
               DAY % (r['at'].day, list(M)[r['at'].month - 1], r['at'].year)) for r in mv[:10])
        html += ('<div class="sec-h"><h2>أحدث ١٠ تغييرات سعر</h2></div>'
                 '<table class="cmp"><thead><tr><th>المنتج</th><th>كان</th><th>بقى</th><th>اتقرأ</th></tr>'
                 '</thead><tbody>' + rows + '</tbody></table>')
    # the sentence may only claim what the pages actually do: a stale read still shows its dated
    # price («السعر بيتحدّث» is written only when the store stopped publishing a price at all)
    html += ('<p class="sub">تغطية القراءة: <b>%s</b> صفحة سعر بسعر مقروء، منهم <b>%s</b> اتقروا النهاردة، '
             'و<b>%s</b> آخر قراية لهم عدّت يومين — وتاريخ قرايته مكتوب جنب السعر على كل واحدة منهم، '
             'فاعرف تاريخ الرقم قبل ما تعتمد عليه.</p>'
             % (egp(have), egp(today_n), egp(stale)))
    out = replace_block(t, 'coverage-block', html)
    if out != t:
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
        changed += 1
    print('%s: تغطية %d صفحة · %d اتقروا النهاردة · %d تغيير' % (page, have, today_n, len(mv)))

    # 3) prices/models/index.html — cheapest and dearest, with their dates
    page = 'prices/models/index.html'
    path = os.path.join(ROOT, page)
    # main, 2 Jan 2027: this block sat on the models hub and named «مناديل مبللة» from the baby
    # section at 36 جنيه — the cheapest page on the whole site, printed under a phones hub. The
    # hub's own rows decide what belongs here: a page the hub does not link is not one of its
    # models, however cheap it is.
    hub_links = set()
    _hub = open(path, encoding='utf-8').read()
    for _m in re.finditer(r'href="\.\./([^"]+\.html)"', _hub):
        hub_links.add('prices/' + _m.group(1))
    live = []
    for p, o in newest.items():
        key = p[len('prices/'):-len('.html')]
        if key in un or o.get('available') == 'out_of_stock':
            continue
        if hub_links and p not in hub_links:
            continue
        name = title_of(p)
        if name and shown_price(p) == int(o['price']):
            live.append((o['price'], name, p, o['read_at'][:10]))
    live.sort()
    def rows_of(items):
        out = ''
        for price, name, p, d in items:
            y, m, dd = d.split('-')
            # main, 2 Jan 2027: a row without data-n is not a row to the hub gates, so the block
            # sat there unchecked. It carries data-n now (and no data-p on purpose: the band gate
            # must not count these rows twice).
            out += ('<tr data-n="%s"><td><a href="%s">%s</a></td><td><b>%s جنيه</b></td>'
                    '<td>%s</td></tr>'
                    % (name.replace('"', '&quot;'), href(page, p), name, egp(price),
                       DAY % (int(dd), list(M)[int(m) - 1], int(y))))
        return out
    html = ('<div class="sec-h"><h2>أرخص ٥ وأغلى ٥ بسعر مقروء</h2></div>'
            '<p>من <b>%s</b> صفحة سعر بسعر مقروء النهاردة أو قبله، وكل رقم جنبه تاريخ قرايته.</p>'
            % egp(len(live)))
    if live:
        html += ('<table class="cmp"><thead><tr><th>أرخص ٥</th><th>السعر</th><th>اتقرأ</th></tr></thead><tbody>'
                 + rows_of(live[:5]) + '</tbody></table>'
                 '<table class="cmp"><thead><tr><th>أغلى ٥</th><th>السعر</th><th>اتقرأ</th></tr></thead><tbody>'
                 + rows_of(live[-5:][::-1]) + '</tbody></table>')
    t = open(path, encoding='utf-8').read()
    out = replace_block(t, 'bands-block', html)
    if out != t:
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
        changed += 1
    print('%s: أرخص/أغلى من %d صفحة' % (page, len(live)))
    # 4) c06.html — the comparison page carries the price of what it compares
    page = 'c06.html'
    path = os.path.join(ROOT, page)
    if os.path.exists(path):
        t = open(path, encoding='utf-8').read()
        out = replace_block(t, 'c06-prices', c06_block(by))
        if out != t:
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
            changed += 1
        print('%s: بلوك سعر المقارنة' % page)

    print('strengthen: %d صفحات اتغيرت%s' % (changed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
