#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One place that writes a price date, so a price can never land without its date.

    from pricedate import stamp
    stamp('prices/irons/x.html')                  # today
    stamp('prices/irons/x.html', '15 ديسمبر 2026')

Every script that writes a price must call this in the same operation. It sets the page's
"الأسعار مقروءة ... <date>" line and its "آخر تحديث: <date>" line to the same day.
"""
import datetime, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def today_text():
    d = datetime.date.today()
    return '%d %s %d' % (d.day, MONTHS[d.month - 1], d.year)


def stamp(path, date_text=None):
    """Set the read date and the update date on one page to the same day."""
    if not os.path.isabs(path):
        path = os.path.join(ROOT, path)
    text = date_text or today_text()
    h = open(path, encoding='utf-8').read()
    before = h
    h = re.sub(r'(الأسعار مقروءة[^<]{0,40}?)\d{1,2}\s+\S+\s+\d{4}', r'\g<1>' + text, h)
    h = re.sub(r'(آخر تحديث:?\s*)\d{1,2}\s+\S+\s+\d{4}', r'\g<1>' + text, h)
    if h != before:
        open(path, 'w', encoding='utf-8').write(h)
    return h != before
