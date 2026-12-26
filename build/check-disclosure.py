#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page's affiliate disclosure names exactly the programs that page links to.

The gate is written from the page list, not from the writer's own output: it reads each page,
counts the affiliate links it holds, and compares that with the disclosure blocks in its footer.

    python3 build/check-disclosure.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
AMZ = re.compile(r'https?://(?:www\.)?amazon\.[a-z.]+', re.I)
JUM = re.compile(r'https?://(?:jmia\.io|jforce\.jumia\.com\.eg)')
DISC = re.compile(r'<div class="disc">(.*?)</div>', re.S)


def main():
    faults = []
    pages = [p for p in glob.glob('**/*.html', recursive=True) if not p.startswith('build/')]
    for rel in sorted(pages):
        t = open(rel, encoding='utf-8').read()
        if 'http-equiv="refresh"' in t or 'location.replace(' in t or '<footer' not in t:
            continue
        blocks = DISC.findall(t)
        has_amz = bool(AMZ.search(t))
        has_jum = bool(JUM.search(t))
        amz_block = any('Amazon Associate' in b for b in blocks)
        jum_block = any('JForce affiliate' in b for b in blocks)
        if has_amz and not amz_block:
            faults.append('%s: Amazon link with no Amazon disclosure' % rel)
        if not has_amz and amz_block:
            faults.append('%s: Amazon disclosure on a page with no Amazon link' % rel)
        if has_jum and not jum_block:
            faults.append('%s: Jumia link with no JForce disclosure' % rel)
        if not has_jum and jum_block:
            faults.append('%s: JForce disclosure on a page with no Jumia link' % rel)
        if len(blocks) > (1 if not (has_amz and has_jum) else 2):
            faults.append('%s: %d disclosure blocks' % (rel, len(blocks)))
    for f in faults[:20]:
        print(f)
    print('%d disclosure faults' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
