#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no page may link a 2b url that the browser sweep found dead.

A dead 2b product does not answer 404. It redirects to a search results page whose heading is
«نتائج البحث عن: ...», and curl only ever sees 403 from that shop. The browser sweep records the
dead ones in build/data/2b-dead.json; this gate keeps any of them from coming back onto a page.

    python3 build/check-2b-dead-links.py
"""
import glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEAD = os.path.join(ROOT, 'build', 'data', '2b-dead.json')


def main():
    if not os.path.exists(DEAD):
        print('2b dead links: no sweep recorded yet · 0 faults')
        return 0
    dead = {d['url'] if isinstance(d, dict) else d for d in json.load(open(DEAD, encoding='utf-8'))}
    faults = []
    # a page prints the link it was given, and that comes from the section data: check both, so a
    # dead url cannot sit in the data waiting for the next rebuild to put it back on a page
    paths = glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)
    # only the data that builds a page: section-*.json. The 2b catalog is our own record of what
    # the shop carries, and a dead url there is history, not a link a reader can click.
    paths += glob.glob(os.path.join(ROOT, 'build', 'data', 'section-*.json'))
    for p in paths:
        if os.path.basename(p) == '2b-dead.json':
            continue
        try:
            s = open(p, encoding='utf-8').read()
        except OSError:
            continue
        for u in dead:
            if u in s:
                faults.append('%s still links a dead 2b product: %s'
                              % (os.path.relpath(p, ROOT), u))
    for f in faults[:20]:
        print(f)
    print('2b dead links: %d known dead · %d faults' % (len(dead), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
