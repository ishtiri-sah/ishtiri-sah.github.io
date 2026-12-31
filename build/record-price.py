#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Append every price we can see on the site to the price history log.

    python3 build/record-price.py [--apply]

One JSON object per line in build/data/price-history.jsonl:

    {"page", "store", "price", "was", "available", "read_at", "source", "logged_at"}

The log is append-only. A reading is identified by (page, read_at): the same reading is never
written twice, and an older reading is never overwritten. Nothing here reads the merchant: it
records the price the page already carries, with the read date printed on that page.

Availability comes from the page's own state, not from the wording of a notice: a page carrying
the «المنتج اتشال من المتجر» headline is `delisted`, one carrying «غير متوفر حاليًا` is
`out_of_stock`, and a page with neither is `in_stock`.
"""
import importlib.util
import glob, json, os, re, sys
from datetime import datetime as _now

def _future(stamp):
    """A read time after now is not a reading: it is a page time read as a clock."""
    try:
        return _now.strptime(stamp[:16], '%Y-%m-%dT%H:%M') > _now.now()
    except Exception:
        return False

from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
APPLY = '--apply' in sys.argv
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
PRICE = re.compile(r'class="pnum">\s*([\d,]+)')
WAS = re.compile(r'قبل الخصم\s*([\d,]+)')
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})\s*الساعة\s*([\d:]+)\s*(صباح[ًا]+|مساء[ًا]+)')
URL = re.compile(r'class="pbtn" href="([^"]+)"')


def reading(path):
    t = open(path, encoding='utf-8').read()
    flat = t.translate(AR)
    p, w, r = PRICE.search(flat), WAS.search(flat), READ.search(flat)
    if not p or not r:
        return None
    day, month, year, clock, half = r.groups()
    if month not in MONTHS:
        return None
    parts = [int(x) for x in clock.split(':') if x.strip().isdigit()]
    if not parts:
        return None
    # a page may print the hour without minutes («الساعة 12 مساءً»): a valid read time, not a crash
    hh = parts[0]
    mm = parts[1] if len(parts) > 1 else 0
    ss = parts[2] if len(parts) > 2 else 0
    if half.startswith('مساء') and hh != 12:
        hh += 12
    if half.startswith('صباح') and hh == 12:
        hh = 0
    read_at = datetime(int(year), MONTHS[month], int(day), hh, mm, ss).isoformat()
    if 'المنتج اتشال من المتجر' in t:
        avail = 'delisted'
    elif 'unavailable-notice' in t:
        avail = 'out_of_stock'
    else:
        avail = 'in_stock'
    u = URL.search(t)
    return {
        'page': os.path.relpath(path, ROOT).replace(os.sep, '/'),
        'store': 'raneen' if 'raneen.com' in t else ('2b' if '2b.com.eg' in t else
                                                     ('samsung' if 'samsung.com' in t else 'other')),
        'price': int(p.group(1).replace(',', '')),
        'was': int(w.group(1).replace(',', '')) if w else None,
        'available': avail,
        'read_at': read_at,
        'source': u.group(1) if u else None,
        # main, 31 Dec: this pass reads a page, not a store. A row it writes can only be
        # attributed if the page states how the price was read and where from; without both the
        # row is refused rather than logged without a method (the 10:32 rows had no method).
        'method': None,
    }


def load_keys():
    keys = set()
    if os.path.exists(LOG):
        for line in open(LOG, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            keys.add((o.get('page'), o.get('read_at')))
    return keys


def main():
    # the identity of a reading is readlog's, not this file's: keying on the raw stored read_at
    # made the dry run count 899 readings the apply then wrote none of (22 Dec 21:39 vs 21:39:00)
    spec = importlib.util.spec_from_file_location('readlog', os.path.join(ROOT, 'build', 'readlog.py'))
    rl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rl)
    keys = rl.load_keys()
    added, seen, already = 0, 0, 0
    future = []
    now = datetime.now().replace(microsecond=0).isoformat()
    out = []
    unattributed = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        r = reading(path)
        if not r:
            continue
        seen += 1
        if rl.key(r) in keys:
            already += 1
            continue
        if _future(r['read_at']):
            # a read time later than now is a page clock read as a wall clock (6:53 صباحاً written
            # as 6:53 مساءً). Logging it would put a reading in the future and make every report
            # that trusts the log wrong, so it is refused here and named.
            future.append(r['page'] + ' ' + r['read_at'])
            continue
        if not (r.get('method') and (r.get('source') or '').strip()):
            unattributed.append(r['page'])
            continue
        r['logged_at'] = now
        out.append(r)
    if unattributed:
        print('refused %d row(s) with no method and no source: %s'
              % (len(unattributed), ', '.join(sorted(set(unattributed))[:5])))
    if APPLY and out:
        # the same read logged by apply-reads is the same key: (page, price, minute), store
        # normalised first. Writing twice is a no-op, not a second row.
        added, skipped_by_readlog = rl.append(out)
    else:
        skipped_by_readlog = 0
    if not APPLY:
        added = len(out)
    for f in future[:10]:
        print('refused a future read time:', f)
    print('price history: %d pages with a price, %d new readings, %d already logged, '
          '%d future times refused%s' %
          (seen, added, already + skipped_by_readlog, len(future), '' if APPLY else ' [dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
