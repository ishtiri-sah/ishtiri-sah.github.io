#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The affiliate disclosure on a page names the program that page actually earns from.

main, 26 Dec: the Jumia pages carried the footer line "As an Amazon Associate I earn from
qualifying purchases" while holding no Amazon link at all - a false statement to the reader and a
mix of two tracks we keep apart. The disclosure is conditional, not one line for the whole site:

    page links to amazon.eg  -> the Amazon line
    page links to jmia.io    -> the JForce/Jumia line
    both                     -> both lines
    neither                  -> no line

    python3 build/disclosure.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv

AMZ_BLOCK = ('<div class="disc">As an Amazon Associate I earn from qualifying purchases.<br>'
             '<span class="disc-ar">كشريك في برنامج أمازون، بنكسب عمولة من المشتريات اللي بتتم عن '
             'طريق روابطنا، من غير أي زيادة في السعر اللي بتدفعه.</span></div>')
JUM_BLOCK = ('<div class="disc">As a JForce affiliate I earn a commission on qualifying purchases.<br>'
             '<span class="disc-ar">كشريك في برنامج JForce التابع لجوميا، بنكسب عمولة من المشتريات '
             'اللي بتتم عن طريق روابطنا، من غير أي زيادة في السعر اللي بتدفعه.</span></div>')
AMZ = re.compile(r'https?://(?:www\.)?amazon\.[a-z.]+', re.I)
JUM = re.compile(r'https?://(?:jmia\.io|jforce\.jumia\.com\.eg)')
DISC = re.compile(r'<div class="disc">.*?</div>', re.S)


def want(t):
    """The disclosure block a page must carry, from the affiliate links it actually holds."""
    out = ''
    if AMZ.search(t):
        out += AMZ_BLOCK
    if JUM.search(t):
        out += JUM_BLOCK
    return out


def main():
    pages = [p for p in glob.glob('**/*.html', recursive=True) if not p.startswith('build/')]
    changed = []
    for rel in sorted(pages):
        t = open(rel, encoding='utf-8').read()
        if '<footer' not in t or 'http-equiv="refresh"' in t or 'location.replace(' in t:
            continue
        need = want(t)
        have = ''.join(DISC.findall(t))
        if have == need:
            continue
        body = DISC.sub('', t)
        if need:
            i = body.rfind('</footer>')
            if i < 0:
                continue
            body = body[:i] + need + body[i:]
        changed.append((rel, len(DISC.findall(t)), len(DISC.findall(body))))
        if APPLY:
            open(rel, 'w', encoding='utf-8').write(body)
    amz_only = sum(1 for r, a, b in changed if a and not b)
    for rel, a, b in changed[:8]:
        print('  %s: %d -> %d block(s)' % (rel, a, b))
    print('disclosure: %d page(s) %s (%d lost a block)' % (
        len(changed), 'rewritten' if APPLY else 'would change', amz_only))
    return 0


if __name__ == '__main__':
    sys.exit(main())
