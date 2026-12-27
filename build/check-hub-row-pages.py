#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The gate: a section hub may not link a page the site does not offer.

main, 27 Dec: five section rows linked pages that are not in the sitemap — one baby redirect stub
and four charger copies whose canonical names the accessories page. A reader following such a row
lands on a page Google is told to ignore, and the hub's own count then disagrees with its table.

The rule lives in build/hub-rows-fill.py (one module decides what a row may link); this checks the
result from the page list, so a row that comes back another way is still caught.

    python3 build/check-hub-row-pages.py
"""
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

TABLE = re.compile(r'<table class="cmp".*?</table>', re.S)
ROW = re.compile(r'<tr[^>]*>.*?</tr>', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    fill = _mod('hub_rows_fill', 'build/hub-rows-fill.py')
    rows, faults = 0, []
    for hub in sorted(glob.glob('prices/**/index.html', recursive=True)):
        folder = os.path.dirname(hub)
        text = open(hub, encoding='utf-8').read()
        for table in TABLE.findall(text):
            for r in ROW.findall(table):
                l = LINK.search(r)
                if not l:
                    continue
                tgt = os.path.normpath(os.path.join(folder, l.group(1)))
                if os.path.dirname(tgt) != os.path.normpath(folder):
                    continue
                rows += 1
                if not os.path.exists(tgt):
                    faults.append('%s: row links %s, which does not exist' % (hub, l.group(1)))
                elif not fill.offered(tgt):
                    faults.append('%s: row links %s, which the sitemap does not offer'
                                  % (hub, l.group(1)))
    print('hub row pages: %d row(s) checked · %d fault(s)' % (rows, len(faults)))
    for f in faults[:20]:
        print('  ' + f)
    if rows == 0:
        faults.append('no row was checked — the table markup moved')
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
