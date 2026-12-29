#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a list that suggests a model may not suggest one that is gone.

main, 29 Dec: 24 links on 21 comparison pages pointed at a product the store had stopped selling
or that carried no price. `prune-related-unavailable.py` takes them out; this gate is what stops
one coming back through another writer, and it fails on any suggestion that a reader cannot act on.

    python3 build/check-related-links.py
"""
import datetime
import glob
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    'prune', os.path.join(ROOT, 'build', 'prune-related-unavailable.py'))
prune = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prune)

DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
REL = re.compile(r'<div class="wrap" id="relprod">(.*?)</div></div>', re.S)
CARDS = re.compile(r'<div class="related">(.*?)</div></div></div>', re.S)
HREF = re.compile(r'href="(/[^"]+\.html)"')


def main():
    data = json.load(open(DATA, encoding='utf-8')) if os.path.exists(DATA) else {}
    today = datetime.date.today()
    stale = set()
    for slug, meta in data.items():
        since = (meta or {}).get('since')
        try:
            d = datetime.date.fromisoformat(since) if since else None
        except ValueError:
            d = None
        if d is None or (today - d).days >= 7:
            stale.add('/prices/%s.html' % slug)
    checked = faults = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        text = open(path, encoding='utf-8').read()
        for block in REL.findall(text) + CARDS.findall(text):
            for url in HREF.findall(block):
                checked += 1
                st = prune.state(os.path.join(ROOT, url.lstrip('/')))
                if st == 'no price':
                    faults += 1
                    print(' %s: suggests %s, which has no price' % (os.path.basename(path), url))
                elif st == 'unavailable' and url in stale:
                    faults += 1
                    print(' %s: suggests %s, unavailable for a week or more'
                          % (os.path.basename(path), url))
    if checked == 0:
        print('related links: 0 suggestion(s) read — the gate compared nothing')
        return 1
    if faults:
        print('related links: %d fault(s) across %d suggestion(s)' % (faults, checked))
        return 1
    print('related links: %d suggestion(s), every one still for sale' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
