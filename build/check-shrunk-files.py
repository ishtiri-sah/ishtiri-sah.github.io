#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page that suddenly shrank is a page that got cut off.

A sandbox pause killed a write mid-flight and left one page at 0 bytes. The shell gate caught the
missing tail that time, but a half-written page can also end in a valid closing tag. So the size
of every html file is recorded after a green build, and any file that comes back under half its
recorded size fails the build instead of being committed.

    python3 build/check-shrunk-files.py             # the gate
    python3 build/check-shrunk-files.py --snapshot  # record the sizes after a green build
"""
import glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, 'build', 'data', 'page-sizes.json')
SNAPSHOT = '--snapshot' in sys.argv


def sizes():
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        out[rel] = os.path.getsize(path)
    return out


def main():
    now = sizes()
    if SNAPSHOT:
        json.dump(now, open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
        print('page sizes: %d files recorded' % len(now))
        return 0
    if not os.path.exists(MANIFEST):
        print('page sizes: no manifest yet, %d files seen' % len(now))
        return 0
    was = json.load(open(MANIFEST, encoding='utf-8'))
    bad = []
    for rel, size in now.items():
        old = was.get(rel)
        if old and size < old * 0.5:
            bad.append('%s: %d bytes, was %d' % (rel, size, old))
    for b in bad[:15]:
        print(b)
    print('page sizes: %d files checked against a recorded %d · %d shrank by more than half'
          % (len(now), len(was), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
