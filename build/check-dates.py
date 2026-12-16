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
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel == '404.html':
            continue
        text = open(path, encoding='utf-8').read()
        flat = text.translate(pd.AR)
        pub, reads = pd.page_dates(text)
        if not pub:
            continue
        upd = pd.UPD.search(flat)
        if not upd:
            faults.append('%s: no آخر تحديث line' % rel)
            continue
        upd_d = datetime.date(int(upd.group(6)), pd.M[upd.group(4)], int(upd.group(2)))
        publine = pd.PUB.search(flat)
        if publine:
            pub_d = datetime.date(int(publine.group(6)), pd.M[publine.group(4)], int(publine.group(2)))
            if pub_d != pub:
                faults.append('%s: نُشر says %s, JSON-LD says %s' % (rel, pub_d, pub))
        if upd_d < pub:
            faults.append('%s: آخر تحديث %s is before نُشر %s' % (rel, upd_d, pub))
        if reads and max(reads) > upd_d:
            faults.append('%s: price read %s is after آخر تحديث %s' % (rel, max(reads), upd_d))
    for f in faults:
        print(f)
    print('\n%d date faults' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
