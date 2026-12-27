#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a word is not printed twice in a row inside the same text node.

The unit belongs to the value, so the template must not add it again: «49,999 جنيه جنيه» and
«شوف أسعار أسعار السماعات» are the same bug, and both reached the live site.

    python3 build/check-doubled-words.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = re.compile(r'(?<![\w\u0600-\u06FF])([\u0600-\u06FF]{2,})[ \t\u00A0]+\1(?![\w\u0600-\u06FF])')
# «سى سى» is CC written as two words: the repeat is the unit itself, not a mistake.
KEEP = {'سى'}


def main():
    checked = 0
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        checked += 1
        t = open(path, encoding='utf-8').read()
        t = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S)
        for part in re.split(r'(<[^>]+>)', t):
            if part.startswith('<'):
                continue
            for m in PAT.finditer(part):
                if m.group(1) in KEEP:
                    continue
                sentence = re.sub(r'\s+', ' ', part[max(0, m.start() - 40):m.end() + 40]).strip()
                bad.append((os.path.relpath(path, ROOT).replace(os.sep, '/'), sentence))
    for p, s in bad[:15]:
        print('%s: «%s»' % (p, s[:100]))
    print('doubled words: %d pages checked · %d spots where a word repeats twice in a row'
          % (checked, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
