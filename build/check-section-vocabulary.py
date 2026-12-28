#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page may not talk about another section's product.

main, 28 Dec: the expansion agent's new pages carried a paragraph from the phones template —
«أندرويد 16… قارنه بسبارك جو 3» — standing in a Braun blender page. A reader sees a page about
phones inside a blender; nothing in the build could catch it, because every gate checked
prices, dates and links, never whether the words belong to the section.

Each section has words that only make sense there. A page in another section that contains one
is a fault. The dictionary grows as new sections are generated from templates.

    python3 build/check-section-vocabulary.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# The phrases the phones template writes and no other section can honestly produce. «أندرويد»
# alone is not one of them: an earbud page says «متوافق مع أندرويد» and means it (28 Dec).
WORDS = {
    'mobiles': ['سبارك جو', 'كاميرا سيلفي', 'شاشة سيلفي', '5150 مللي أمبير'],
}


def main():
    faults = []
    for path in sorted(glob.glob('prices/**/*.html', recursive=True)):
        if path.endswith('index.html'):
            continue
        parts = path.split('/')
        if len(parts) < 3:
            continue  # prices/all.html is the catalogue: every section's names belong there
        section = parts[1]
        text = open(path, encoding='utf-8').read()
        for owner, words in WORDS.items():
            if section == owner:
                continue
            for w in words:
                if w in text:
                    faults.append('%s: a %s page carries «%s», which belongs to %s'
                                  % (path, section, w, owner))
                    break
    for f in faults[:20]:
        print(f)
    print('%d page(s) carry another section\'s vocabulary' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
