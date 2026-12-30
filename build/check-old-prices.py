#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a price on record is never hidden, and a price on the page always carries its day.

main, 29 Dec: «السعر مايتشالش أبدًا لأن قرايته قديمة. الرقم يفضل والتاريخ جنبه، والصفحة تروح
طابور قراية». So the old rule (hide anything older than 7 days) is reversed:

  * a page that hides its price while the record behind its box holds one -> fault
  * a page that shows a number with no read day next to it            -> fault
  * a page that shows a dated price read more than 7 days ago         -> not a fault; counted
    as due for a read, which is what puts it in the read queue

    python3 build/check-old-prices.py
"""
import datetime
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('pt', os.path.join(ROOT, 'build', 'pricetruth.py'))
pt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pt)

AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
SHOWN = re.compile(r'<p class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')
BOX = re.compile(r'<div class="pbx"[^>]*>(.*?)</div>', re.S)
PBTN = re.compile(r'class="pbtn" href="(https?://[^"]+)"')


def main():
    now = datetime.datetime.now()
    recs = pt.load()
    # main, 30 Dec: the gate took over 100 seconds, and a slow gate means the read queue is
    # deferred and prices go stale. newest_by_url scanned every record for every page; this
    # index is built once. `--list` prints the pages that are due, so the queue has names.
    by_url = {}
    for d in recs:               # newest first, so the first hit for a url is the newest
        u = d.get('_url')
        if u and d.get('price') and u not in by_url:
            by_url[u] = d
    show_due = '--list' in sys.argv
    faults = shown = hidden = due = 0
    paths = sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True))
    # the 1300 page reads are what made this gate take three minutes on a slow mount; reading
    # them in parallel changes nothing about the verdict, only how long it takes to reach it
    from concurrent.futures import ThreadPoolExecutor
    def _read(p):
        try:
            return open(p, encoding='utf-8').read()
        except OSError:
            return ''
    with ThreadPoolExecutor(max_workers=16) as ex:
        texts = dict(zip(paths, ex.map(_read, paths)))
    for path in paths:
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = texts.get(path, '')
        flat = t.translate(AR)
        box = BOX.search(t)
        btn = PBTN.search(box.group(1)) if box else None
        rec = by_url.get(pt.norm_url(btn.group(1))) if btn else None
        if 'unavailable-notice' in t:
            continue
        if 'data-stale="1"' in t:
            hidden += 1
            if rec and rec.get('price'):
                faults += 1
                print(' %s: hides a price the record holds (%s, read %s)'
                      % (rel, '{:,}'.format(int(rec['price'])), (rec.get('read_at') or '')[:10]))
            continue
        if not SHOWN.search(t):
            continue
        shown += 1
        ds = [datetime.date(int(y), M[m], int(d)) for d, m, y in READ.findall(flat) if m in M]
        if not ds:
            faults += 1
            print(' %s: shows a price with no read day next to it' % rel)
            continue
        age = now - datetime.datetime.combine(max(ds), datetime.time())
        if age > datetime.timedelta(days=7):
            due += 1
            if show_due:
                print(' %s: read %s (%d days)' % (rel, max(ds).isoformat(), age.days))
    print('old prices: %d show a dated price · %d due for a read (older than 7d) · '
          '%d hide one · %d faults' % (shown, due, hidden, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
