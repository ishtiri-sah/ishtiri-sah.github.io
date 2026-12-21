#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write one recorded read onto its page: the price and the line that says when we read it.

The section data file is the record (price, Cairo read time, store). This puts that record on
the page it belongs to, touching two fields only — the price block and the read line. Nothing
else on the page is rewritten: a page-wide substitution is what once wrote dates over
capacities and a template clone is what once put a phone spec table on 51 pages.

    python3 build/apply-price-read.py --section monitors --slug lenovo-legion-27-10-2b [--apply]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv


def arg(name):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def main():
    section, slug = arg('--section'), arg('--slug')
    if not section or not slug:
        print('need --section and --slug')
        return 2
    data = json.load(open(os.path.join(ROOT, 'build', 'data', 'section-%s.json' % section), encoding='utf-8'))
    rec = next((r for r in data if r['slug'] == slug), None)
    if not rec:
        print('no record for %s' % slug)
        return 2
    path = os.path.join(ROOT, 'prices', section, slug + '.html')
    text = open(path, encoding='utf-8').read()
    price = '{:,}'.format(rec['price'])
    new = re.sub(r'(class="pnum">\s*)[\d,]+', lambda m: m.group(1) + price, text, count=1)
    line = 'مقروء %s الساعة %s %s' % (rec['date'], rec['clock'].rsplit(':', 1)[0], rec['half'])
    new2 = re.sub(r'مقروء\s*\d{1,2}\s+\S+\s+\d{4}\s*الساعة\s*[\d:]+\s*(?:صباحًا|مساءً)',
                  line, new, count=1)
    # the same claim in the page's own description tags and in the sentence that quotes the read
    def fix_desc(m):
        return re.sub(r'[\d,]+(\s*جنيه،\s*مقروء\s*)\d{1,2}\s+\S+\s+\d{4}',
                      lambda x: price + x.group(1) + rec['date'], m.group(0))
    new2 = re.sub(r'content="[^"]*جنيه، مقروء[^"]*"', fix_desc, new2)
    # a page can state the read date without the price in front of it («مقروء 17 ديسمبر 2026 مع
    # المواصفات»). Left alone, the page claims two different read dates in one document.
    new2 = re.sub(r'(مقروء\s*)\d{1,2}\s+\S+\s+\d{4}(\s*مع المواصفات)',
                  lambda m: m.group(1) + rec['date'] + m.group(2), new2)
    new2 = re.sub(r'سعره [\d,]+ جنيه على ([^،]+)، والسعر ده مقروء \d{1,2}\s+\S+\s+\d{4} الساعة [\d:]+ (صباحًا|مساءً)',
                  lambda m: 'سعره %s جنيه على %s، والسعر ده مقروء %s الساعة %s %s'
                            % (price, m.group(1), rec['date'], rec['clock'].rsplit(':', 1)[0], rec['half']),
                  new2, count=1)

    if new2 == new and new == text:
        print('%s: nothing to change (already %s)' % (slug, price))
        return 0
    old_price = re.search(r'class="pnum">\s*([\d,]+)', text)
    old_line = re.search(r'مقروء\s*\d{1,2}\s+\S+\s+\d{4}[^<]{0,30}', text)
    print('%s: %s -> %s · %s -> %s' % (slug,
                                       old_price.group(1) if old_price else '?', price,
                                       old_line.group(0)[:28] if old_line else '?', line))
    if APPLY:
        open(path, 'w', encoding='utf-8').write(new2)
    return 0


if __name__ == '__main__':
    sys.exit(main())
