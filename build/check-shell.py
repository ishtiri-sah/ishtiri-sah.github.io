#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page must be a whole page, and every page that carries an Amazon link must disclose it.

Two faults that shipped:
  * a page rebuilt without its tail — no footer, no </body> — so it lost the affiliate
    disclosure and the site navigation;
  * an Amazon affiliate link on a page with no disclosure line, which is a program violation,
    not a cosmetic one.

    python3 build/check-shell.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AMZ = re.compile(r'https?://(?:www\.)?amazon\.[a-z.]+', re.I)
DISC = 'لو اشتريت من لينك أمازون'


def main():
    faults = []
    pages = [p for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)
             if '/build/' not in p and os.path.basename(p) != '404.html']
    for path in sorted(pages):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        if 'location.replace(' in t or 'http-equiv="refresh"' in t:
            continue  # a redirect stub is not a page
        if '</body>' not in t or not t.rstrip().endswith('</html>'):
            faults.append('%s: page has no closing body/html — the tail is missing' % rel)
        elif '<footer' not in t:
            faults.append('%s: page has no footer' % rel)
        if AMZ.search(t) and DISC not in t:
            faults.append('%s: Amazon link with no affiliate disclosure' % rel)
    for f in faults:
        print(f)
    print('\n%d shell faults' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
