#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The home page is a shop window: at most 12 cards per section, then a link to the section.

A section that lists 22 cards stops being a window and becomes an index. This keeps the first
12 (four full rows in the three-column grid, so the block never looks cut) and adds a real,
visible link to the section page. Idempotent.

    python3 build/cap-home-sections.py [--apply]
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
LIMIT = 12
MORE = ('<p class="more-row"><a class="more-link" href="%s">شوف كل حاجة في القسم ←</a></p>')


def main():
    path = os.path.join(ROOT, 'index.html')
    h = open(path, encoding='utf-8').read()
    out, last, changed = [], 0, 0
    for m in list(re.finditer(r'<div class="grid3">', h)):
        start = m.end()
        depth, end = 1, None
        for t in re.finditer(r'<div\b|</div>', h[start:]):
            depth += -1 if t.group(0) == '</div>' else 1
            if depth == 0:
                end = start + t.start()
                break
        if end is None:
            continue
        body = h[start:end]
        m = re.match(r'.*', body)
        cards = list(re.finditer(r'<article class="mcard"[^>]*>.*?</article>', body, re.S))
        if len(cards) <= LIMIT:
            continue
        head = h[:m.start()]
        sec = list(re.finditer(r'<div class="sec-h">.*?<a href="([^"]+)"', head, re.S))
        if not sec:
            continue
        href = sec[-1].group(1)
        keep = body[:cards[LIMIT - 1].end()]
        out.append((start, end, keep))
        out.append((end + len('</div>'), end + len('</div>'), MORE % href))
        changed += 1
    for s, e, new in reversed(out):
        h = h[:s] + new + h[e:]
    print('%d home sections capped at %d cards%s' % (changed, LIMIT, '' if APPLY else ' (dry run)'))
    if APPLY and changed:
        open(path, 'w', encoding='utf-8').write(h)


if __name__ == '__main__':
    main()
