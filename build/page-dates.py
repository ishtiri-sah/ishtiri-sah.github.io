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
import dates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
BACK = {v: k for k, v in M.items()}
PUB = re.compile(r'(نُ?شر\s+)(\d{1,2})(\s+)(' + '|'.join(M) + r')(\s+)(\d{4})')
UPD = re.compile(r'(آخر تحديث:?\s*)(\d{1,2})(\s+)(' + '|'.join(M) + r')(\s+)(\d{4})')
# the second page-level date line, «آخر تحديث للصفحة: 18 ديسمبر 2026، 6:25:32»: it carries a
# time, so it never matched UPD and stayed behind when a price was read again
UPD2T = re.compile(r'(آخر تحديث للصفحة:\s*)(\d{1,2})\s+(\S+)\s+(\d{4})،\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(صباح[اًً]|مساء[اًً])')
UPD2 = re.compile(r'(آخر تحديث للصفحة:\s*)(\d{1,2})(\s+)(' + '|'.join(M) + r')(\s+)(\d{4})')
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


def only_pages():
    out = []
    for i, a in enumerate(sys.argv):
        if a == '--only' and i + 1 < len(sys.argv):
            out.append(sys.argv[i + 1])
    return out


def main():
    apply = '--apply' in sys.argv
    only = only_pages()
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if only and rel not in only:
            continue
        if rel in ('404.html',):
            continue
        text = open(path, encoding='utf-8').read()
        pub, reads = page_dates(text)
        if not pub and not reads:
            continue
        newest = max(reads) if reads else pub
        upd = max(pub, newest) if pub else newest
        # Never backwards: read the page's own stated update date through the shared module, so
        # every spelling (Arabic-Indic digits, with or without a time) counts.
        try:
            cands = []
            for mm in re.finditer('آخر تحديث', text):
                got = dates.parse_one(text[mm.start():mm.start() + 80])
                if got:
                    cands.append(got[0])
            cur = (max(cands), True) if cands else None
        except dates.BadDate as e:
            # A page whose date line is not a date is reported, not silently skipped - but it
            # does not stop the run for every other page.
            print('BAD DATE LINE %s: %s' % (rel, e))
            cur = None
        if cur and cur[0] > upd:
            print('kept the newer page date %s over %s: %s' % (cur[0], upd, rel))
            upd = cur[0]
        # A card's date is its price read date (check-card-dates-internal owns it). The page's
        # own update line is a different statement, so the card blocks are held out of every
        # substitution here and put back unchanged.
        import re as _re
        cards = []
        def _hold(mm):
            cards.append(mm.group(0))
            return '\x00CARD%d\x00' % (len(cards) - 1)
        text = _re.sub(r'<article class="(?:card|mcard)"[^>]*>.*?</article>', _hold, text, flags=_re.S)
        out = text
        if pub:
            out = DPUB.sub('"datePublished": "%s"' % pub.isoformat(), out, count=1)
        if DMOD.search(out):
            out = DMOD.sub('"dateModified": "%s"' % upd.isoformat(), out, count=1)
        if pub:
            out = PUB.sub(lambda m: m.group(1) + iso_to_ar(pub), out)
        out = UPD.sub(lambda m: m.group(1) + iso_to_ar(upd), out)
        out = UPD2.sub(lambda m: m.group(1) + iso_to_ar(upd) + '، ' + m.group(0).split('، ', 1)[1]
                       if '، ' in m.group(0) else m.group(1) + iso_to_ar(upd), out)
        # a date moved to today keeps its old clock time, which can be ahead of now: a page that
        # says it was updated at 6:25 PM while it is 4:34 PM is the same lie as a future read
        now = datetime.datetime.now()

        def _fix(m):
            d = datetime.date(int(m.group(4)), M[m.group(3)], int(m.group(2)))
            hh, mm = int(m.group(5)), int(m.group(6))
            ss = int(m.group(7) or 0)
            if m.group(8).startswith('مساء') and hh < 12:
                hh += 12
            if d == now.date() and datetime.datetime(d.year, d.month, d.day, hh, mm, ss) > now:
                hh2, ap = (now.hour % 12 or 12), ('مساءً' if now.hour >= 12 else 'صباحاً')
                return '%s%s، %d:%02d:%02d %s' % (m.group(1), iso_to_ar(d), hh2, now.minute, now.second, ap)
            return m.group(0)
        out = UPD2T.sub(_fix, out)
        for i, card in enumerate(cards):
            out = out.replace('\x00CARD%d\x00' % i, card)
        if out != text:
            changed += 1
            if apply:
                open(path, 'w', encoding='utf-8').write(out)
    print('%d pages %s' % (changed, 'aligned' if apply else 'need aligning'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
