#!/usr/bin/env python3
"""Gate: a product page must be reachable from its own section index, not only from all.html.

Main, 22 Dec: check-orphans said "no orphans" while 146 mobile pages had no link from
/prices/mobiles/. It counted a link anywhere on the site, and /prices/all.html links everything -
1,275 links on one page. Google reads that as weak navigation, so the pages stayed "unknown to
Google". The rule this gate holds: a product's own section page links it. all.html does not count.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    hub = open(os.path.join(ROOT, 'prices', 'index.html'), encoding='utf-8').read()
    hub_links = set(re.findall(r'href="([^"]+)"', hub))
    checked, faults = 0, []
    for idx in sorted(glob.glob(os.path.join(ROOT, 'prices', '*', 'index.html'))):
        section = os.path.dirname(idx)
        page = open(idx, encoding='utf-8').read()
        linked = set(re.findall(r'href="([^"]+\.html)"', page))
        for p in sorted(glob.glob(os.path.join(section, '*.html'))):
            base = os.path.basename(p)
            if base == 'index.html' or base.startswith('index-'):
                continue
            if 'data-delisted="1"' in open(p, encoding='utf-8').read():
                continue
            checked += 1
            sec = os.path.basename(section)
            if base not in linked and (sec + '/' + base) not in hub_links:
                faults.append('%s: not linked from %s' % (os.path.relpath(p, ROOT), os.path.relpath(idx, ROOT)))
    if faults:
        print('orphan pages: %d product(s) with no link from their own section, of %d checked' % (len(faults), checked))
        for f in faults[:15]:
            print('  ' + f)
        return 1
    print('orphan pages: %d product(s) checked, every one is linked from its own section index' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
