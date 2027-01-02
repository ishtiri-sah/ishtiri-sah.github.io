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
# main, 2 Jan 2027: the same rule covers a title that carries a content-update month instead of a
# read date — «· محدّث ديسمبر 2026». One rule on the whole site: the date lives in the description,
# never in the title. The month-year leaves the title and is written into the description if the
# description does not already carry it.
MONTHS = 'يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر'
MONTHYEAR = re.compile(r'\s*[·—–-]\s*(?:محدّث|تحديث)\s*(?:' + MONTHS + r')\s*\d{4}')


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
        if not m:
            continue
        # main, 2 Jan 2027: the read date belongs in the description, never in the title — the
        # title is what Google shows, and a parenthesised date pushes the price out of the
        # snippet. So every title that carries a date loses it, not only a stale one. The price
        # stays while its read is fresh; it leaves only when the read behind it is stale.
        title_text = m.group(2)
        is_stale = stale(title_text, today)
        if MONTHYEAR.search(title_text) and not ANY.search(title_text):
            new_title = re.sub(r'\s{2,}', ' ', MONTHYEAR.sub('', title_text)).strip()
            if new_title == title_text:
                continue
            stamp = MONTHYEAR.search(title_text).group(0).lstrip(' ·—–-').strip()
            new = text[:m.start(2)] + new_title + text[m.end(2):]
            dm = re.search(r'<meta name="description" content="([^"]*)"', new)
            if dm and stamp not in dm.group(1):
                desc = dm.group(1)
                if len(desc) + len(stamp) + 2 <= 160:
                    new = new[:dm.start(1)] + stamp + ' — ' + desc + new[dm.end(1):]
            changed += 1
            print('%s: %s' % (rel, new_title))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
            continue
        if not ANY.search(title_text):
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
            if not is_stale:
                break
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
    print('titles that lost a read date: %d%s' % (changed, '' if APPLY else ' [dry]'))


if __name__ == '__main__':
    main()
