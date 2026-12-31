#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A read date in a title only while it is still fresh: three days, then it goes.

main, 31 Dec: «سعر في العنوان لازم يكون مقروء في آخر ٣ أيام، وإلا العنوان مبيشيلش تاريخ خالص».
A title is what a search result shows; a date in it that the page can no longer stand behind
(«مقروء 14 ديسمبر» on a page whose prices were read since) is worse than no date at all, because
it dates the whole result. The price stays on the page with its own date; only the title loses it.

    python3 build/title-read-date-age.py [--apply]
"""
import datetime, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DAYS = 3
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6, 'يوليو': 7,
     'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DAY = r'\d{1,2}\s+(?:' + '|'.join(M) + r')\s+\d{4}'
TITLE = re.compile(r'(<title>)(.*?)(</title>)', re.S)
# «(مقروء 25 ديسمبر 2026)» and «· 25 ديسمبر 2026» are the two shapes a date takes in a title
PAREN = re.compile(r'\s*[\(\[]\s*(?:مقروء[ة]?\s*)?' + DAY + r'\s*[\)\]]')
BARE = re.compile(r'\s*[·—–-]\s*(?:مقروء[ة]?\s*)?' + DAY)
ANY = re.compile(DAY)


def stale(title, today):
    for m in ANY.finditer(title):
        d, mon, y = re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})', m.group(0)).groups()
        if mon not in M:
            continue
        if (today - datetime.date(int(y), M[mon], int(d))).days > DAYS:
            return True
    return False


def main():
    today = datetime.date.today()
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        text = open(path, encoding='utf-8').read()
        m = TITLE.search(text)
        if not m or not stale(m.group(2), today):
            continue
        new_title = PAREN.sub('', m.group(2))
        new_title = BARE.sub('', new_title)
        new_title = re.sub(r'\s{2,}', ' ', new_title).strip()
        # the price the date belonged to leaves with it: a title that keeps «من 174 جنيه» and
        # loses «مقروء 25 ديسمبر» is the same stale claim with the evidence removed
        brand = ''
        bm = re.search(r'\s*\|\s*اشتري صح\s*$', new_title)
        if bm:
            brand = new_title[bm.start():]
            new_title = new_title[:bm.start()].strip()
        for sep in (':', '·'):
            i = new_title.find(sep)
            if i > 0 and re.search(r'[\d٠-٩]', new_title[i:]):
                new_title = new_title[:i].strip()
                break
        new_title = (new_title + brand).strip()
        if new_title == m.group(2):
            continue
        new = text[:m.start(2)] + new_title + text[m.end(2):]
        changed += 1
        print('%s: %s' % (rel, new_title))
        if APPLY:
            open(path, 'w', encoding='utf-8').write(new)
    print('titles that lost an old read date: %d%s' % (changed, '' if APPLY else ' [dry]'))


if __name__ == '__main__':
    main()
