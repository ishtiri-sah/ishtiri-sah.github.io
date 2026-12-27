#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add the short intro and the decision summary to a comparison page.

    python3 build/apply-compare.py [--apply]

The copy lives in build/data/compare.json, keyed by page: {"intro": ..., "verdict": ...}. The
intro goes right after the page's opening (before الخلاصة السريعة), the verdict right before
الأسئلة الشائعة. Both are wrapped in markers so a re-run replaces them instead of stacking.
No price may appear in this text: prices come from the read, with their date.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'compare.json')
APPLY = '--apply' in sys.argv
PRICE = re.compile(r'[\d,]{3,}\s*(?:جنيه|ج\.م)')


def strip(s, tag):
    return re.sub(r'<!--%s:start-->.*?<!--%s:end-->' % (tag, tag), '', s, flags=re.S)


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    bad = [k for k, v in data.items() if PRICE.search(v.get('intro', '') + v.get('verdict', ''))]
    if bad:
        print('refused: price inside comparison copy:', ', '.join(bad))
        return 1
    n = 0
    for rel, parts in sorted(data.items()):
        path = os.path.join(ROOT, rel)
        s = open(path, encoding='utf-8').read()
        s = strip(strip(s, 'compare-intro'), 'compare-verdict')
        anchor = s.find('الخلاصة السريعة')
        if anchor < 0 or not parts.get('intro'):
            print('no anchor:', rel)
            continue
        head = s.rfind('<', 0, anchor)
        s = s[:head] + '<!--compare-intro:start-->' + parts['intro'] + '<!--compare-intro:end-->' + s[head:]
        anchor2 = s.find('الأسئلة الشائعة')
        if anchor2 > 0 and parts.get('verdict'):
            head2 = s.rfind('<', 0, anchor2)
            # main, 23 Dec: every page now shows its FAQ, and the verdict belongs above that
            # section, not inside its heading: when the anchor sits inside the rendered block,
            # step back to the block's own marker.
            faq = s.rfind('<!--faq-visible:start-->', 0, anchor2)
            if faq > 0 and s.find('<!--faq-visible:end-->', faq, anchor2) < 0:
                head2 = faq
            s = s[:head2] + '<!--compare-verdict:start-->' + parts['verdict'] + '<!--compare-verdict:end-->' + s[head2:]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
        n += 1
    print('comparison copy %s: %d pages' % ('written' if APPLY else 'would write', n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
