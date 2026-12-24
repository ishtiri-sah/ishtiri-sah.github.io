#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a comparison page that has a video on the channel carries the video block.

Main, 24 Dec: eight comparison pages had a video ready on the channel and no link to it. The block
is one shape everywhere (c98 is the reference), so the rule is data, not memory: every page named
in build/data/page-videos.json must carry <!-- video:start --> with that video's ID.

A page with a block that is not in the map is a fault too - a video nobody recorded is a video
nobody will keep working.

    python3 build/check-page-videos.py
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, 'build', 'data', 'page-videos.json')
BLOCK = re.compile(r'<!-- video:start -->.*?<!-- video:end -->', re.S)


def main():
    data = json.load(open(MAP, encoding='utf-8'))
    faults = []
    for page, spec in sorted(data.items()):
        vid = spec['vid'] if isinstance(spec, dict) else spec
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            faults.append('%s: named in page-videos.json but the page does not exist' % page)
            continue
        t = open(path, encoding='utf-8').read()
        m = BLOCK.search(t)
        if not m:
            faults.append('%s: has video %s on the channel and no video block' % (page, vid))
        elif vid not in m.group(0):
            faults.append('%s: the block carries another video, not %s' % (page, vid))
    for path in sorted(os.listdir(ROOT)):
        if not path.endswith('.html'):
            continue
        t = open(os.path.join(ROOT, path), encoding='utf-8').read()
        if BLOCK.search(t) and path not in data:
            faults.append('%s: carries a video block that page-videos.json does not record' % path)
    for f in faults:
        print(f)
    print('page videos: %d page(s) mapped, %d fault(s)' % (len(data), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
