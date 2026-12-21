#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One nav item that reaches every section, on every page.

The navbar listed 12 items and covered 8 of the 30 sections, so a reader on a product page
could not see that the other 20 existed. Adding 20 items would break the bar; one «كل الأقسام»
item pointing at prices/index.html, which links all 30, fixes the reach without the clutter.

The prefix is taken from the page's own الأسعار link inside the nav, so the path is right at
every depth and nothing outside the nav is touched. Idempotent: the item carries a marker.

    python3 build/add-all-sections-nav.py --apply
    python3 build/check-sections-in-prices.py   # the gate (runs inside build/finish.py)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# the nav's own الأسعار link carries the prefix the page needs: «../../» on a deep page,
# «/» on the pages built with absolute paths
NAV = re.compile(r'(<nav class="cats"[^>]*><a href="([^"]*?)prices/">الأسعار</a>)')


def main():
    changed = 0
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path or os.path.basename(path) == '404.html':
            continue
        text = open(path, encoding='utf-8').read()
        if 'class="cats"' not in text:
            continue
        checked += 1
        if 'كل الأقسام' in text:
            continue
        new, n = NAV.subn(lambda m: m.group(1) + '<a href="%sprices/#all">كل الأقسام</a>' % m.group(2),
                          text, count=1)
        if n and new != text:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('all-sections nav: %d pages %s, %d pages with a nav'
          % (changed, 'written' if APPLY else 'need it', checked))
    return 0


if __name__ == '__main__':
    sys.exit(main())
