#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A unit is printed once. «49,999 جنيه جنيه» is the same word twice because the value already
carried its unit and the script added another.

Only a word repeated twice with nothing but spaces between it inside one text node is touched,
so two table cells that legitimately say «سنة» are left alone.

    python3 build/fix-doubled-words.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAT = re.compile(r'(?<![\w\u0600-\u06FF])([\u0600-\u06FF]{2,})[ \t\u00A0]+\1(?![\w\u0600-\u06FF])')
# «سى سى» is CC written as two words: the repeat is the unit, not a mistake.
KEEP = {'سى'}
SKIP_DIRS = ('.git',)


def main():
    changed = 0
    spots = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if any('/%s/' % d in path for d in SKIP_DIRS):
            continue
        t = open(path, encoding='utf-8').read()
        # work on text nodes only: tags become newlines, so cell-to-cell repeats are untouched
        parts = re.split(r'(<[^>]+>)', t)
        out = []
        n_here = 0
        for part in parts:
            if part.startswith('<'):
                out.append(part)
                continue
            def repl(m):
                nonlocal n_here
                if m.group(1) in KEEP:
                    return m.group(0)
                n_here += 1
                return m.group(1)
            out.append(PAT.sub(repl, part))
        if n_here:
            changed += 1
            spots += n_here
            if APPLY:
                open(path, 'w', encoding='utf-8').write(''.join(out))
    print('doubled words: %d spots on %d pages %s' % (spots, changed, 'fixed' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
