#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep a section answer's numbers true to the page under it.

The answers live in build/data/section-answers.json as written prose, and add-section-answer.py
places them once: a page that already carries the block is left alone. So when the price list
changed, the sentence kept saying what the page used to hold — on 27 Dec the baby answer still
said 183 prices after a duplicate row left the page, and chargers still said 182.

The numbers come from build/section-facts.py, the same module the gate asks, so the sentence and
the check cannot disagree about how many prices a page has.

    python3 build/sync-section-answers.py [--apply]
"""
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = 'build/data/section-answers.json'

COUNT = re.compile(r'(\d[\d,]*)(\s+)(سعر|موبايل|جهاز|موديل)')
DATE = re.compile(r'(أحدث قراية\s+)(\d{1,2} \S+ 20\d\d)')


def _facts():
    spec = importlib.util.spec_from_file_location('section_facts',
                                                  os.path.join(ROOT, 'build', 'section-facts.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    if not os.path.exists(DATA):
        print('section answers: no data file')
        return 0
    sf = _facts()
    data = json.load(open(DATA, encoding='utf-8'))
    changed = 0
    for page, d in sorted(data.items()):
        if not os.path.exists(page):
            continue
        f = sf.facts(page)
        if not f:
            print('  %s: no prices on the page, answer left alone' % page)
            continue
        count, cheap, dear, newest = f
        answer = d['answer']
        new = answer
        m = COUNT.search(new)
        if m and int(m.group(1).replace(',', '')) != count:
            new = new[:m.start(1)] + str(count) + new[m.end(1):]
        # the cheapest and dearest are only rewritten where the sentence already states them:
        # inserting a number into prose this script did not write is not a rewrite, it is a guess
        for old, want in ((r'أرخصها\s+([\d,]+)', cheap), (r'أغلاها\s+([\d,]+)', dear),
                          (r'من\s+([\d,]+) جنيه', cheap), (r'لـ([\d,]+) جنيه', dear)):
            new = re.sub(old, lambda mm: mm.group(0).replace(mm.group(1), sf.fmt(want)), new, count=1)
        if newest:
            new = DATE.sub(lambda mm: mm.group(1) + newest, new, count=1)
        if new != answer:
            print('  %s: %s' % (page, 'numbers rewritten'))
            d['answer'] = new
            changed += 1
    if changed and APPLY:
        json.dump(data, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('section answers: %d answer(s) %s' % (changed, 'rewritten' if APPLY else 'to rewrite'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
