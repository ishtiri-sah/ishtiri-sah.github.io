#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remove a «لمين الجهاز ده» block that describes a different section's product.

main, 28 Dec: the note block on 44 price pages was copied from the phones template — a Braun
blender page told the reader about a 5150 mAh battery and «قارنه بسبارك جو 3». A block that
describes another product is worse than no block: it is confidently wrong.

The words come from check-section-vocabulary.py, so the writer and the gate agree on what
"another section's product" means. The block is removed, not rewritten: the real note is the
expansion agent's to generate from the section's own template.

    python3 build/strip-foreign-notes.py [--apply]
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv

spec = importlib.util.spec_from_file_location('csv', os.path.join(ROOT, 'build', 'check-section-vocabulary.py'))
csv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(csv)
WORDS = csv.WORDS
BLOCK = re.compile(r'<!-- note:start -->.*?<!-- note:end -->\s*', re.S)


def main():
    stripped = 0
    for path in sorted(glob.glob('prices/**/*.html', recursive=True)):
        if path.endswith('index.html'):
            continue
        section = path.split('/')[1]
        t = open(path, encoding='utf-8').read()
        out = t
        for owner, words in WORDS.items():
            if section == owner:
                continue
            def drop(m):
                nonlocal stripped
                if any(w in m.group(0) for w in words):
                    stripped += 1
                    return ''
                return m.group(0)
            out = BLOCK.sub(drop, out)
        if out != t:
            print('%s: foreign note removed' % path)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    print('%s: %d block(s) removed' % ('applied' if APPLY else 'dry run', stripped))
    return 0


if __name__ == '__main__':
    sys.exit(main())
