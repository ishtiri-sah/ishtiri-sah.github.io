#!/usr/bin/env python3
"""Put the price a comparison page shows into the tag, so a sentence that claims it can be checked.

The published HTML is the source (build-pages.py is frozen), so this reads the page, takes the
model name from the h3 next to each tier line, and adds data-model / data-price to that line.
Idempotent: a line that already carries data-price is left alone. --apply writes, otherwise dry.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# <h3>name</h3><p class="tierline">السعر: 18,350 جنيه (…)
LINE = re.compile(r'<h3>([^<]{1,40})</h3><p class="tierline"(?![^>]*data-price)>'
                  r'السعر:\s*([\d,]+)\s*جنيه')


def main():
    pages = touched = lines = 0
    for dirpath, _, names in os.walk(ROOT):
        if '/.git' in dirpath or '/build' in dirpath:
            continue
        for n in names:
            if not n.endswith('.html'):
                continue
            p = os.path.join(dirpath, n)
            t = open(p, encoding='utf-8').read()
            if 'class="tierline"' not in t:
                continue
            pages += 1
            new, k = LINE.subn(lambda m: '<h3>%s</h3><p class="tierline" data-model="%s" data-price="%s">'
                               'السعر: %s جنيه' % (m.group(1), m.group(1).strip(),
                                                   m.group(2).replace(',', ''), m.group(2)), t)
            if k:
                lines += k
                touched += 1
                if APPLY:
                    open(p, 'w', encoding='utf-8').write(new)
    print('price attrs: %d pages with tier lines · %d lines on %d pages%s'
          % (pages, lines, touched, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
