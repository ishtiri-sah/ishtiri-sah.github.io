#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Three FAQ answers that name a model by its family name instead of the model on the page.

Main, 23 Dec: a name in a comparison page's structured data that is not one of the cards on the
page is a fault. These three are the cases where the sentence is still true — it is the wording
that pointed at a product the page does not compare.

  c60: «زي S60UA» is the series name of the card سامسونج LS24A600UCMXEG, so name the card.
  c82: the extender and the bigger Deco are other products; the advice holds without their codes.
  c89: «مع Max و G20» named two Bissell models the page does not compare.

    python3 build/fix-faq-wording.py [--apply]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
EDITS = {
    'c60.html': [('زي S60UA.', 'زي سامسونج LS24A600UCMXEG.')],
    'c82.html': [('المقوي RE705X متوافق مع EasyMesh',
                  'المقويات اللي بتدعم EasyMesh بتتوافق مع أجهزة تانية'),
                 ('وحتى 4-6 غرف في X20', 'وحتى 4-6 غرف في النسخ الأكبر')],
    'c89.html': [('وبتيجي مع Max و G20.', 'وبتيجي مع بعض النسخ مش مع كلها.')],
}


def main():
    n = 0
    for rel, pairs in EDITS.items():
        path = os.path.join(ROOT, rel)
        s = open(path, encoding='utf-8').read()
        for old, new in pairs:
            if s.count(old) != 1:
                print('SKIP %s: «%s» appears %d time(s)' % (rel, old[:40], s.count(old)))
                continue
            s = s.replace(old, new, 1)
            n += 1
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
    print('faq wording: %d sentence(s) %s' % (n, 'rewritten' if APPLY else '(dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
