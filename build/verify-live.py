#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the live site after a push, not the working tree.

Three pages, three questions each: did a conflict marker reach the page, did a page end up with
more than one Amazon block, and does the page still have its own title. Picks pages at random
from the sitemap so it is not always the same three.

    python3 build/verify-live.py            # 3 random pages from the sitemap
    python3 build/verify-live.py --page prices/5g.html
"""
import argparse
import random
import re
import sys
import urllib.request

BASE = 'https://ishtiri-sah.github.io/'
MARK = re.compile(r'^(<{7}|={7}$|>{7})', re.M)


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')


def sitemap_pages():
    xml = get(BASE + 'sitemap-2026.xml')
    return [u.replace(BASE, '') for u in re.findall(r'<loc>([^<]+)</loc>', xml)]


def check(rel):
    try:
        t = get(BASE + rel)
    except Exception as exc:
        return ['%s: لم تفتح — %s' % (rel, exc)]
    faults = []
    if MARK.search(t):
        faults.append('%s: علامة تعارض على اللايف' % rel)
    cards = t.count('<section class="model">')
    blocks = t.count('<!-- amz:start -->')
    if blocks > max(1, cards):
        faults.append('%s: %d بلوك أمازون لـ%d كارت' % (rel, blocks, cards))
    title = re.search(r'<title>([^<]{5,})', t)
    if not title:
        faults.append('%s: مفيش عنوان' % rel)
    elif re.search(r'\{\{|undefined|lorem', title.group(1), re.I):
        faults.append('%s: العنوان فيه بقايا قالب' % rel)
    return faults


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', action='append', default=[])
    ap.add_argument('--count', type=int, default=3)
    a = ap.parse_args()
    pages = a.page or random.sample(sitemap_pages(), a.count)
    bad = []
    for rel in pages:
        f = check(rel)
        print(('  ok   ' if not f else '  FAIL ') + rel)
        bad += f
    for f in bad:
        print('    ' + f)
    print('live check: %d pages · %d faults' % (len(pages), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
