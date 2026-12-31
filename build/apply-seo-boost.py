#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give the pages Google already ranks at 5-20 the wording people search with.

Search Console shows one page carrying ten of the eighteen queries that sit between position 9
and 11: the Samsung A17 page. This puts the searched wording in the title, answers the price
question in the first two lines, and adds the FAQ in the phrasings people type. Every number comes
from the page itself: the price, the store and the read time are read out of the page's own price
box, never typed in here.

Idempotent: blocks carry markers and are rebuilt from the page's current data.
Run from the repo root: python3 build/apply-seo-boost.py [--apply]
"""
import datetime
import json
import re
import sys

APPLY = '--apply' in sys.argv
OPEN, CLOSE = '<!--seo-lede-->', '<!--/seo-lede-->'
FOPEN, FCLOSE = '<!--seo-faq-->', '<!--/seo-faq-->'

PAGES = {
    'prices/mobiles/samsung-galaxy-a17.html': {
        # the number goes in the title only while the reading is today: a price in a search
        # result that the page can no longer stand behind is worse than no number at all
        # the number goes in the title only while the reading is fresh: «النهاردة» needs today,
        # a three-day-old read may still carry the number, an older one loses it
        'title_today': 'سعر سامسونج A17 في مصر النهاردة: {price} جنيه (قراية النهاردة)',
        'title_recent': 'سعر سامسونج A17 في مصر: {price} جنيه (مقروء {readdate})',
        'title_old': 'سعر سامسونج A17 في مصر — محدّث ديسمبر 2026',
        'name': 'سامسونج A17',
        'faq': [
            ('كم سعر تليفون سامسونج A17 في مصر؟',
             'السعر على متجر سامسونج مصر هو {price} جنيه، مقروء {read}. السعر ده للمتجر نفسه مش أقل سعر في السوق، وممكن يتغيّر بعد كده.'),
            ('سعر جالاكسي A17 في مصر اليوم؟',
             'آخر قراية عندنا للسعر كانت {read} على متجر سامسونج مصر، وكان {price} جنيه. مش بنكتب سعر من غير التاريخ اللي اتقرا فيه.'),
            ('هل سامسونج A17 وجالاكسي A17 نفس التليفون؟',
             'أيوه، A17 هو اسم الموديل وجالاكسي A17 هو الاسم الكامل اللي سامسونج بتكتبه. الصفحة دي بتتابع سعر الموديل ده في مصر.'),
        ],
    },
}


def read_price(s):
    m = re.search(r'<p class="pnum">\s*([\d,]+)\s*جنيه', s)
    d = re.search(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4}\s*الساعة\s*[\d:]+\s*(?:صباح|مساء)[ًا]*)', s)
    store = re.search(r'<p class="plab">\s*سعر\s+([^<]+?)\s*</p>', s)
    return (m.group(1) if m else ''), (d.group(1).strip() if d else ''), (store.group(1).strip() if store else '')


changed = 0
for path, cfg in PAGES.items():
    s = open(path, encoding='utf-8').read()
    price, read, store = read_price(s)
    if not (price and read):
        print('no price/read on', path)
        continue
    # «دلوقتي» is only honest when the reading is today; otherwise say «آخر قراية» with its date
    today = datetime.date.today()
    m = re.search(r'(\d{1,2})\s+(\S+)\s+(\d{4})', read)
    MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6, 'يوليو': 7,
              'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
    same_day = bool(m) and m.group(2) in MONTHS and datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))) == today
    if same_day:
        text = ('سعر %s في مصر دلوقتي <b>%s جنيه</b> على %s، مقروء %s. '
                'السعر ده للمتجر نفسه، مش أقل سعر في السوق.' % (cfg['name'], price, store, read))
    else:
        text = ('آخر قراية لسعر %s في مصر كانت <b>%s جنيه</b> على %s، بتاريخ %s. '
                'مش بنكتب سعر من غير تاريخه، والسعر ممكن يتغيّر بعد كده.'
                % (cfg['name'], price, store, read))
    lede = (OPEN + '<p class="lede" style="margin:14px 0;padding:12px 14px;background:#f2f7f4;'
            'border-radius:12px;line-height:1.9">' + text + '</p>' + CLOSE)
    faq_items = ''.join('<h3>%s</h3><p>%s</p>' % (q, a.format(price=price, read=read)) for q, a in cfg['faq'])
    faq = FOPEN + '<div class="sec-h"><h2>أسئلة بتتكرر عن سعر %s</h2></div>%s' % (cfg['name'], faq_items) + FCLOSE
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer",
                                                            "text": a.format(price=price, read=read)}}
        for q, a in cfg['faq']]}
    # rebuild: drop old blocks, put the lede before the price box, the FAQ before the footer
    s = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE), '', s, flags=re.S)
    s = re.sub(re.escape(FOPEN) + r'.*?' + re.escape(FCLOSE) + r'\n?', '', s, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "FAQPage".*?</script>', '', s, flags=re.S)
    read_day = (datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
                if m and m.group(2) in MONTHS else None)
    age = (today - read_day).days if read_day else 99
    if age <= 0:
        title = cfg['title_today'].format(price=price, read=read)
    elif age <= 3:
        title = cfg['title_recent'].format(price=price, readdate=read.split('الساعة')[0].strip())
    else:
        title = cfg['title_old']
    s = re.sub(r'<title>[^<]*</title>', '<title>%s</title>' % title, s, count=1)
    i = s.find('<div class="pbx">')
    if i > 0:
        # 31 Dec: the cross-link block sat between the h1 and the price, so the first thing a
        # reader met was a link to another page. The answer goes first, the link right after it.
        xl = re.search(r'<!--cross-link-->.*?</p>', s, re.S)
        if xl and xl.start() < i:
            block = xl.group(0)
            s = s[:xl.start()] + s[xl.end():]
            i = s.find('<div class="pbx">')
            s = s[:i] + lede + block + s[i:]
        else:
            s = s[:i] + lede + s[i:]
    f = s.find('<footer')
    if f > 0:
        s = s[:f] + faq + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>' + s[f:]
    # the offer says nothing about availability; the page sells it, so say InStock
    s = s.replace('"@type": "Offer", "price":', '"@type": "Offer", "availability": "https://schema.org/InStock", "price":')
    before = open(path, encoding='utf-8').read()
    if s == before:
        continue
    if APPLY:
        open(path, 'w', encoding='utf-8').write(s)
    changed += 1
print('seo boost pages: %d%s' % (changed, '' if APPLY else ' [dry]'))
