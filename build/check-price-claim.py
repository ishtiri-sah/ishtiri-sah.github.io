#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page may not say «السعر بيتحدّث» while it prints a price.

This is the general form of the fault found on c99.html on 26 Dec: a sentence refreshed its date
every build and kept saying the price was still being updated, next to a published number. The
sentence is written by whichever pass owns it, so the check lives on the page: if a price box shows
digits, nothing on that page may claim the price is being updated or not published.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PNUM = re.compile(r'<p class="pnum"[^>]*>(.*?)</p>', re.S)
CLAIMS = ('السعر بيتحدّث', 'السعر مش منشور دلوقتي', 'السعر غير معروض')


def main():
    bad = 0
    for p in sorted(glob.glob('**/*.html', recursive=True)):
        if p.startswith(('build/', '_site/')):
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        m = PNUM.search(s)
        if not m:
            continue
        box = re.sub(r'<[^>]+>', '', m.group(1))
        if not re.search(r'[0-9٠-٩]', box):
            continue                      # no price shown: the claim may stand
        for claim in CLAIMS:
            if claim in s:
                print('FAIL %s: shows a price and still claims «%s»' % (p, claim))
                bad += 1
                break
    print('price claim: %d page(s) contradict themselves' % bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
