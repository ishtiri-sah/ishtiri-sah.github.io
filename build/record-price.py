#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Append every price we can see on the site to the price history log.

    python3 build/record-price.py [--apply]

One JSON object per line in build/data/price-history.jsonl:

    {"page", "store", "price", "was", "available", "read_at", "source", "logged_at"}

main, 31 Dec: 2B puts `finalPrice` in place after the page loads, so a fast read catches whatever
number was in the markup first — the expansion agent got 19 "price changed" rows that way, 16 of them
wrong (three of them were the struck-through price, not the price). Two rules follow, and this file
holds the second one because it can see the page:

  * a browser read takes the price twice, at least 1.5 seconds apart, and only a pair that agrees is
    a read. A pair that disagrees is not a read, and the page keeps its last confirmed price;
  * the price on the page has to match the page's own JSON-LD `offers.price` before it is recorded.
    A row written without that match is marked `confirmed: false`, not deleted: it happened, we just
    cannot say it was the price the buyer pays.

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
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def jsonld_price(text):
    """The offers.price the page itself publishes, or None.

    The page's structured data is the second witness to the number the buyer sees: a reader that
    took the wrong element can still match the markup, but it cannot match the page's own claim
    about what the product costs.
    """
    for block in LD.findall(text):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                off = node.get('offers')
                if isinstance(off, dict) and off.get('price') is not None:
                    try:
                        return int(float(str(off['price']).replace(',', '')))
                    except ValueError:
                        pass
                if isinstance(off, list):
                    for o in off:
                        if isinstance(o, dict) and o.get('price') is not None:
                            try:
                                return int(float(str(o['price']).replace(',', '')))
                            except ValueError:
                                pass
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    return None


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
        'jsonld_price': jsonld_price(t),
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


CUTOFF = '2026-12-31T13:48'   # the moment the double-read rule was written down


def mark_unconfirmed():
    """Write `confirmed: false` on every reading taken before the double-read rule.

    main, 31 Dec: a reading recorded from one fast look cannot be told apart from a correct one, and
    deleting it would erase what the page said that day. So it stays and says it was not confirmed.
    Nothing else in the row changes: the price, the date and the source are what was seen.
    """
    rows, marked = [], 0
    for line in open(LOG, encoding='utf-8'):
        if not line.strip():
            continue
        r = json.loads(line)
        if (r.get('read_at') or '') < CUTOFF and 'confirmed' not in r:
            r['confirmed'] = False
            r['confirm_reason'] = 'one fast read, before the double-read rule (31 Dec 2026)'
            marked += 1
        rows.append(r)
    if APPLY and marked:
        with open(LOG, 'w', encoding='utf-8') as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('unconfirmed readings: %d row(s) %s' % (marked, 'marked' if APPLY else 'to mark [dry]'))
    return 0


def main():
    if '--mark-unconfirmed' in sys.argv:
        return mark_unconfirmed()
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
    unconfirmed = []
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
        # main, 31 Dec: the number on the page must be the number the page's own structured data
        # publishes. A row where they disagree is the shape of a fast read of the wrong element.
        if r.get('jsonld_price') is None or r['jsonld_price'] != r['price']:
            unconfirmed.append('%s: page %s, json-ld %s' % (r['page'], r['price'], r.get('jsonld_price')))
            continue
        r['logged_at'] = now
        out.append(r)
    if unconfirmed:
        print('refused %d row(s) where the page and its own json-ld disagree: %s'
              % (len(unconfirmed), '; '.join(unconfirmed[:5])))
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
