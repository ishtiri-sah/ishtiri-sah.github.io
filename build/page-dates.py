#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One meaning per date, on every page.

  نُشر            = the day the page first went live (JSON-LD datePublished).
  آخر تحديث       = the last day the content actually changed: never before the
                    publish date, never before the newest price read on the page.
  مقروء <day>     = when that price was read from the shop.

    python3 build/page-dates.py --apply   # align every page
    python3 build/check-dates.py          # the gate (runs inside build/finish.py)
"""
import datetime, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
BACK = {v: k for k, v in M.items()}
PUB = re.compile(r'(نُ?شر\s+)(\d{1,2})(\s+)(' + '|'.join(M) + r')(\s+)(\d{4})')
UPD = re.compile(r'(آخر تحديث:?\s*)(\d{1,2})(\s+)(' + '|'.join(M) + r')(\s+)(\d{4})')
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
DPUB = re.compile(r'"datePublished":\s*"(\d{4})-(\d{2})-(\d{2})"')
DMOD = re.compile(r'"dateModified":\s*"(\d{4})-(\d{2})-(\d{2})"')


def iso_to_ar(d):
    return '%d %s %d' % (d.day, BACK[d.month], d.year)


def page_dates(text):
    flat = text.translate(AR)
    reads = [datetime.date(int(c), M[b], int(a)) for a, b, c in READ.findall(flat)]
    m = DPUB.search(flat)
    pub = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
    return pub, reads


def main():
    apply = '--apply' in sys.argv
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel in ('404.html',):
            continue
        text = open(path, encoding='utf-8').read()
        pub, reads = page_dates(text)
        if not pub and not reads:
            continue
        newest = max(reads) if reads else pub
        upd = max(pub, newest) if pub else newest
        out = text
        if pub:
            out = DPUB.sub('"datePublished": "%s"' % pub.isoformat(), out, count=1)
        if DMOD.search(out):
            out = DMOD.sub('"dateModified": "%s"' % upd.isoformat(), out, count=1)
        if pub:
            out = PUB.sub(lambda m: m.group(1) + iso_to_ar(pub), out)
        out = UPD.sub(lambda m: m.group(1) + iso_to_ar(upd), out)
        if out != text:
            changed += 1
            if apply:
                open(path, 'w', encoding='utf-8').write(out)
    print('%d pages %s' % (changed, 'aligned' if apply else 'need aligning'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
