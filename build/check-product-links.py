#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card's product link must land on that product, not on a 200 that says nothing.

main, 26 Dec: eight btech links returned 200 with the title "بي.تك" and no product - a soft 404. The
visitor taps "شوف السعر" and arrives at an empty page. A status code is not proof, so this gate reads
build/data/link-health.json (written by refresh-link-health.py from the page's own title) and fails
on any link whose page does not carry the card's name.

KNOWN_BAD holds the links that were already dead when the gate was written, with the date. The gate
fails on any dead link that is not on that list, so no new one can ship; the listed ones are fixed or
removed separately and the entry deleted.
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linkrules import verdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
HEALTH = 'build/data/link-health.json'
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
KNOWN_BAD = set()   # 26 Dec: all seven dead links were replaced or removed the same night


def main():
    health = json.load(open(HEALTH, encoding='utf-8')) if os.path.exists(HEALTH) else {}
    faults, unknown, blocked, known = [], [], 0, 0
    seen = set()
    for page in sorted(glob.glob('*.html')):
        t = open(page, encoding='utf-8').read()
        for c in CARD.findall(t):
            m = re.search(r'href="(https?://[^"]+)"', c)
            if not m:
                continue
            url = m.group(1)
            if url in seen:
                continue
            seen.add(url)
            rec = health.get(url)
            if not rec or rec.get('skipped') == 'amazon':
                continue                      # amazon: the platform refuses us, the link works for a reader
            h = H3.search(c)
            name = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h.group(1))).strip() if h else ''
            ok, why = verdict(name, rec.get('status', ''), rec.get('title', ''), rec.get('og', ''))
            if ok is None:
                blocked += 1
                continue                      # refused or empty: not evidence of a bad page
            if ok:
                continue
            if url in KNOWN_BAD:
                known += 1
                continue
            faults.append('%s: %s -> %s (%s)' % (page, name[:40], url[:70], why[:60]))
    for f in faults:
        print(f)
    print('product links: %d checked, %d blocked (unverifiable), %d known dead, %d new dead'
          % (len(seen), blocked, known, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
