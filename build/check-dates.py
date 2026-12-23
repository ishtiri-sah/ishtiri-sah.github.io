#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish, update and price-read dates must agree on every page."""
import datetime, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'build'))
import importlib.util
spec = importlib.util.spec_from_file_location('pd', os.path.join(ROOT, 'build', 'page-dates.py'))
pd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pd)


def main():
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel == '404.html':
            continue
        checked += 1
        text = open(path, encoding='utf-8').read()
        flat = text.translate(pd.AR)
        pub, reads = pd.page_dates(text)
        if not pub and not reads:
            continue
        # On a page of cards, every date belongs to a card and check-card-dates-internal owns
        # the comparison; the page-level rule would compare one card's read with another's date.
        import re as _re
        if '<article class="card"' in text or '<article class="mcard"' in text:
            flat = _re.sub(r'<article class="(?:card|mcard)"[^>]*>.*?</article>', '', flat, flags=_re.S)
        upd = pd.UPD.search(flat)
        if not upd:
            # an index or listing page carries no page-level date line; its cards carry their
            # own read dates, and the stale-date fault below is what protects the rest
            continue
        upd_d = datetime.date(int(upd.group(6)), pd.M[upd.group(4)], int(upd.group(2)))
        publine = pd.PUB.search(flat) if pub else None
        if publine:
            pub_d = datetime.date(int(publine.group(6)), pd.M[publine.group(4)], int(publine.group(2)))
            if pub_d != pub:
                faults.append('%s: نُشر says %s, JSON-LD says %s' % (rel, pub_d, pub))
        u2 = pd.UPD2.search(flat)
        if u2 and reads:
            u2_d = datetime.date(int(u2.group(6)), pd.M[u2.group(4)], int(u2.group(2)))
            if u2_d < max(reads):
                faults.append('%s: آخر تحديث للصفحة %s is before the price read %s'
                              % (rel, u2_d, max(reads)))
        if pub and upd_d < pub:
            faults.append('%s: آخر تحديث %s is before نُشر %s' % (rel, upd_d, pub))
        if reads and max(reads) > upd_d:
            faults.append('%s: price read %s is after آخر تحديث %s' % (rel, max(reads), upd_d))
    for f in faults:
        print(f)
    print('\n%d date faults, %d pages checked' % (len(faults), checked))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
