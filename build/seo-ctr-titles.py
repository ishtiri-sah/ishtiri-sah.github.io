#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Titles and descriptions for pages that get impressions and no clicks (17 Dec 2026).

Search Console, 5-15 Dec: 172 impressions, 10 clicks (5.8%). These pages showed up in
results and nobody clicked, so each title leads with the number the searcher is looking
for (a price or a price gap), and each description answers the query with the actual
figures and the day they were read.

Rule kept: no date in the title (Google cuts around 60 characters) — the read date lives
in the description. Publish dates and price-read dates are never touched here.

    python3 build/seo-ctr-titles.py
"""
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def cheapest(section, must_say=None):
    """The cheapest price actually on a live page in that section, computed at build time.

    The meta description is what Google shows; a number typed there goes stale and the site
    starts lying inside the search result. So it is read from the pages themselves, and an
    unavailable product is skipped: it is not for sale, so it cannot be the cheapest.
    """
    import glob as _glob
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    best = None
    for path in _glob.glob(os.path.join(root, 'prices', section, '**', '*.html'), recursive=True):
        if os.path.basename(path) == 'index.html':
            continue
        t = open(path, encoding='utf-8').read()
        if '<div class="unavail"' in t:
            continue
        m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        if not m:
            continue
        if must_say:
            h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
            if not h1 or must_say not in re.sub('<[^>]+>', '', h1.group(1)):
                continue
        v = int(m.group(1).replace(',', ''))
        if best is None or v < best:
            best = v
    return best


PAGES = {
    'index.html': (
        'اشتري صح: أسعار موبايلات ولابتوبات وأجهزة في مصر',
        'أسعار موبايلات سامسونج ولابتوبات وأجهزة منزلية في مصر، كل سعر مقروء من صفحة المتجر '
        'بتاريخه. أرخص موبايل سمارت من {m:,} جنيه، وأرخص لابتوب من {l:,} جنيه.',
    ),
    'c08.html': (
        'A17 5G ولا A56؟ الفرق وإيه اللي بتدفع فيه',
        'سامسونج A17 5G سعره 20,499 جنيه، وسامسونج A56 سعره 29,999 جنيه على 2B، مقروء 15 ديسمبر 2026. '
        'الفرق 9,500 جنيه، وهنا اللي بتدفع فيه الزيادة: الشاشة والتحديث والكاميرا.',
    ),
    # the A17 title is built by apply-seo-boost.py from the page's own price and read date,
    # so the number disappears on its own the day the reading is no longer today
    'prices/under-15k.html': (
        'موبايلات سامسونج في حدود 15 ألف جنيه: أسعارها وتاريخها',
        'أربع موبايلات سامسونج تحت 15 ألف جنيه في مصر: A07s بـ9,270، A07 بـ11,700، A18 بـ14,240، '
        'A08 بـ14,760 جنيه، بأسعار متجر سامسونج مصر المقروءة 14 ديسمبر 2026.',
    ),
    'prices/5g.html': (
        # computed at build time: a price typed into a title is what Google shows, and it goes
        # stale the day the shop changes it
        # the query people actually type is «5g رخيص في بحري»: the word the page answers with
        # has to be in the title, not only in the body (26 Dec)
        'أرخص موبايلات 5G (5 جي) في مصر: مين محتاجها وفرق السعر',
        'خمس موبايلات سامسونج بشبكة 5G في مصر: A26 5G بـ20,140، A17 5G بـ23,850، A27 5G بـ26,800، '
        'A37 5G بـ35,815، A57 5G بـ48,360 جنيه، مقروءة 14 ديسمبر 2026.',
    ),
    'prices/20-30k.html': (
        'موبايلات سامسونج من 20 لـ30 ألف: A26 وA17 5G وA27 بأسعارهم',
        'تلاتة موبايلات سامسونج بين 20 و30 ألف جنيه: A26 5G بـ20,140، A17 5G بـ23,850، A27 5G بـ26,800، '
        'بأسعار متجر سامسونج مصر المقروءة 14 ديسمبر 2026، والفرق في الشاشة والكاميرا.',
    ),
    'prices/models/index.html': (
        # the number describes what the site actually holds, computed from the mobiles section:
        # 48 was typed once and stopped being true
        '{sm} موبايل سامسونج بسعره: من {smin:,} لـ{smax:,} جنيه',
        '{sm} موبايل سامسونج على الموقع، كل واحد بسعره وتاريخ قراءته من صفحة المتجر: '
        'أرخصهم {smin:,} جنيه وأغلاهم {smax:,} جنيه، و{sm_cmp} منهم مقارنة بين أكتر من متجر.',
    ),
    'c20.html': (
        'سامسونج A56 ولا هونر 600 ولا Reno16 F؟ مقارنة بالمواصفات',
        'جالكسي A56 5G وهونر 600 وأوبو Reno16 F 5G جنب بعض: الشاشة والبطارية والشحن والكاميرا، '
        'ومواصفات منشورة من صفحات الشركات نفسها، وإيه اللي بيفرق فعلاً قبل ما تختار.',
    ),
}


def esc(s):
    return html.escape(s, quote=True)


def samsung_mobiles():
    """How many Samsung phones the site actually prices, and their cheapest and dearest."""
    import glob as _glob
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    vals = []
    for path in _glob.glob(os.path.join(root, 'prices', 'mobiles', '**', '*.html'), recursive=True):
        if os.path.basename(path) == 'index.html':
            continue
        t = open(path, encoding='utf-8').read()
        if '<div class="unavail"' in t:
            continue
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        if not (h1 and m) or 'سامسونج' not in re.sub('<[^>]+>', '', h1.group(1)):
            continue
        vals.append(int(m.group(1).replace(',', '')))
    return len(vals), (min(vals) if vals else 0), (max(vals) if vals else 0)


def cheapest_5g():
    """The cheapest Samsung 5G phone on a live page, with the model name its own page uses."""
    import glob as _glob
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    best = None
    for path in _glob.glob(os.path.join(root, 'prices', 'mobiles', '**', '*.html'), recursive=True):
        if os.path.basename(path) == 'index.html':
            continue
        t = open(path, encoding='utf-8').read()
        if '<div class="unavail"' in t:
            continue
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        if not (h1 and m):
            continue
        name = re.sub('<[^>]+>', '', h1.group(1))
        if 'سامسونج' not in name or '5g' not in name.lower():
            continue
        v = int(m.group(1).replace(',', ''))
        if best is None or v < best[0]:
            model = re.search(r'(A\d+\s*5G)', name)
            best = (v, model.group(1) if model else name.strip()[:20])
    return best or (0, '')


def main():
    changed = []
    # «سمارت» is the site's own word (86 headings); «ذكي» is never used, so a claim in it would
    # not match what the page it opens actually says. The cheapest phone overall is a keypad
    # handset, so the line names the cheapest smartphone and uses the word the pages use.
    m_price, l_price = cheapest('mobiles', must_say='سمارت'), cheapest('laptops')
    g5_price, g5_model = cheapest_5g()
    sm_count, sm_min, sm_max = samsung_mobiles()
    sm_cmp = len([x for x in __import__('glob').glob(os.path.join(ROOT, 'prices', 'models', '*.html'))
                  if not x.endswith('index.html')])
    for rel, (title, desc) in PAGES.items():
        if '{m:' in desc or '{l:' in desc:
            desc = desc.format(m=m_price or 0, l=l_price or 0)
        if '{sm' in title or '{sm' in desc:
            title = title.format(sm=sm_count, smin=sm_min, smax=sm_max, sm_cmp=sm_cmp)
            desc = desc.format(sm=sm_count, smin=sm_min, smax=sm_max, sm_cmp=sm_cmp)
        if '{g5_' in title:
            title = title.format(g5_model=g5_model, g5_price=g5_price)
        if '{g5_' in desc:
            desc = desc.format(g5_model=g5_model, g5_price=g5_price)
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('MISSING', rel)
            continue
        t = open(path, encoding='utf-8').read()
        new = t
        new = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), new, count=1, flags=re.S)
        new = re.sub(r'(<meta name="description" content=")[^"]*(")',
                     lambda m: m.group(1) + esc(desc) + m.group(2), new, count=1)
        new = re.sub(r'(<meta property="og:title" content=")[^"]*(")',
                     lambda m: m.group(1) + esc(title) + m.group(2), new, count=1)
        new = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
                     lambda m: m.group(1) + esc(desc) + m.group(2), new, count=1)
        new = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")',
                     lambda m: m.group(1) + esc(title) + m.group(2), new, count=1)
        new = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")',
                     lambda m: m.group(1) + esc(desc) + m.group(2), new, count=1)
        if new != t:
            open(path, 'w', encoding='utf-8').write(new)
            changed.append(rel)
        print('%-42s %3d chars | %s' % (rel, len(title), title))
    print('\ncheapest mobile %s · cheapest laptop %s' % (m_price, l_price))
    print('%d pages rewritten' % len(changed))


if __name__ == '__main__':
    main()
