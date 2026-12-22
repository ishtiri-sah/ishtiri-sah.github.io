#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One place that knows what a date looks like on this site.

Three tools each carried their own date regex and each one only matched one spelling, so a
stamp with no time, or a date in Arabic-Indic digits, went past silently: 127 price blocks and
76 cards were skipped or moved backwards by tools that believed they had found nothing.

The rule here: if a string carries a month name, it is a date and it must parse. A string that
looks like a date and does not parse raises, so a caller can never mistake "I could not read it"
for "there is no date".

    python3 build/dates.py --self-test
"""
import datetime
import re
import sys

AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
M = {m: i + 1 for i, m in enumerate(MONTHS)}
BACK = {v: k for k, v in M.items()}
MONTH_ALT = '|'.join(MONTHS)

# day + month name + year, with an optional time after it (، 4:16 ص / 4:16:00 مساءً)
DATE = re.compile(r'(\d{1,2})\s+(' + MONTH_ALT + r')\s+(\d{4})'
                  r'(?:\s*[،,]\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(صباح[اًً]|مساء[اًً]|ص|م))?')
# anything that carries a month name is treated as a date attempt
LOOKS_LIKE_DATE = re.compile(r'(\d{1,2})\s*(' + MONTH_ALT + r')')


class BadDate(ValueError):
    """A string that carries a month name but is not a date this site can read."""


def normalize(text):
    return text.translate(AR)


def parse_one(text):
    """Parse the first date in text. Returns (date, has_time) or raises BadDate."""
    flat = normalize(text)
    m = DATE.search(flat)
    if not m:
        if LOOKS_LIKE_DATE.search(flat):
            raise BadDate('looks like a date, cannot parse: %r' % text[:80])
        return None
    d = datetime.date(int(m.group(3)), M[m.group(2)], int(m.group(1)))
    return d, bool(m.group(4))


def find_all(text):
    """Every date in text, as (match, date, has_time). Raises if a date-shaped string fails."""
    flat = normalize(text)
    out = []
    for m in DATE.finditer(flat):
        out.append((m, datetime.date(int(m.group(3)), M[m.group(2)], int(m.group(1))),
                    bool(m.group(4))))
    for m in LOOKS_LIKE_DATE.finditer(flat):
        if not DATE.match(flat, m.start()):
            raise BadDate('looks like a date, cannot parse: %r' % flat[m.start():m.start() + 40])
    return out


def fmt_ar(d, with_time=None):
    """«15 ديسمبر 2026» — with_time may be '، 4:16 ص' when the caller has a real clock."""
    s = '%d %s %d' % (d.day, BACK[d.month], d.year)
    return s + (with_time or '')


def latest(d1, d2):
    """The later of two dates; either may be None."""
    if d1 is None:
        return d2
    if d2 is None:
        return d1
    return max(d1, d2)


def self_test():
    cases = [
        ('15 ديسمبر 2026', datetime.date(2026, 12, 15), False),
        ('١٥ ديسمبر ٢٠٢٦', datetime.date(2026, 12, 15), False),
        ('آخر تحديث 15 ديسمبر 2026، 4:16 ص', datetime.date(2026, 12, 15), True),
        ('السعر مقروء ٢٢ ديسمبر ٢٠٢٦', datetime.date(2026, 12, 22), False),
        ('السعر مقروء 22 ديسمبر 2026، 10:45 مساءً', datetime.date(2026, 12, 22), True),
    ]
    bad = 0
    for text, want, want_time in cases:
        got = parse_one(text)
        ok = got and got[0] == want and got[1] == want_time
        if not ok:
            bad += 1
            print('SELFTEST FAIL %r -> %r (wanted %s, time=%s)' % (text, got, want, want_time))
    for junk in ['15 ديسمبر', '٣٢ يناير ٢٠٢٦']:
        try:
            parse_one(junk)
            if junk == '15 ديسمبر':
                bad += 1
                print('SELFTEST FAIL: %r has no year and was accepted' % junk)
        except (BadDate, ValueError):
            pass
    print('dates self-test: %d cases, %d failures' % (len(cases) + 2, bad))
    return bad


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        sys.exit(1 if self_test() else 0)
    print(__doc__)
